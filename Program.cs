using System.Text.Json.Serialization;
using CatalogoGalactico.Data;
using CatalogoGalactico.Services;
using Microsoft.EntityFrameworkCore;
using CatalogoGalactico.Models;
using Microsoft.AspNetCore.Identity;
using CatalogoGalactico.Middleware;
using Serilog;
using System.Text;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.IdentityModel.Tokens;
using Microsoft.OpenApi;
using Microsoft.AspNetCore.Authorization;
using System.Threading.RateLimiting;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.AspNetCore.HttpOverrides;
using IPNetwork = System.Net.IPNetwork;
var builder = WebApplication.CreateBuilder(args);
builder.Host.UseSerilog((contexto, configuracion) =>
    configuracion
        .ReadFrom.Configuration(contexto.Configuration)
        .Enrich.FromLogContext());
var connectionString = builder.Configuration.GetConnectionString("DefaultConnection")
    ?? throw new InvalidOperationException("Falta la cadena de conexión DefaultConnection");

builder.Services.AddDbContext<AppDbContext>(options =>
    options.UseMySql(
        connectionString,
        new MySqlServerVersion(Version.Parse(builder.Configuration["MySql:Version"] ?? "8.4.0"))
    ));

builder.Services.AddControllers()
    .AddJsonOptions(options =>
    {
        options.JsonSerializerOptions.Converters.Add(
            new JsonStringEnumConverter());
    });

builder.Services.AddOpenApi(options =>
{
    options.AddDocumentTransformer((document, context, cancellationToken) =>
    {
        var components = document.Components
            ??= new OpenApiComponents();

        var securitySchemes = components.SecuritySchemes
            ??= new Dictionary<string, IOpenApiSecurityScheme>();

        securitySchemes["Bearer"] = new OpenApiSecurityScheme
        {
            Type = SecuritySchemeType.Http,
            Scheme = "bearer",
            BearerFormat = "JWT",
            Description = "Ingrese el token JWT. No incluya el prefijo Bearer."
        };

        return Task.CompletedTask;
    });

    options.AddOperationTransformer((operation, context, cancellationToken) =>
    {
        var metadata = context.Description
            .ActionDescriptor.EndpointMetadata;

        bool requiereToken = metadata
            .OfType<IAuthorizeData>().Any();

        bool permiteAnonimo = metadata
            .OfType<IAllowAnonymous>().Any();

        if (requiereToken && !permiteAnonimo)
        {
            operation.Security ??= [];

            operation.Security.Add(new OpenApiSecurityRequirement
            {
                [new OpenApiSecuritySchemeReference(
                    "Bearer", context.Document)] = []
            });
        }

        return Task.CompletedTask;
    });
});

builder.Services.AddScoped<IPersonajeService, PersonajeService>();
builder.Services.AddScoped<ICardService, CardService>();
builder.Services.AddScoped<IMisionService, MisionService>();
builder.Services.AddScoped<IEventoService, EventoService>();
builder.Services.AddScoped<IPasswordHasher<Usuario>, PasswordHasher<Usuario>>();
builder.Services.AddScoped<IUsuarioService, UsuarioService>();
builder.Services.AddScoped<IArmaService, ArmaService>();
builder.Services.AddSingleton<IProteccionService, ProteccionService>();
builder.Services.AddScoped<IAuthService, AuthService>();
builder.Services.AddScoped<ITokenService, TokenService>();
var jwtClave = builder.Configuration["Jwt:Clave"]
    ?? throw new InvalidOperationException("Falta Jwt:Clave");
if (Encoding.UTF8.GetByteCount(jwtClave) < 32)
    throw new InvalidOperationException("Jwt:Clave debe tener al menos 32 bytes.");

builder.Services.AddAuthentication(options =>
{
    options.DefaultAuthenticateScheme =
        JwtBearerDefaults.AuthenticationScheme;

    options.DefaultChallengeScheme =
        JwtBearerDefaults.AuthenticationScheme;

    options.DefaultScheme =
        JwtBearerDefaults.AuthenticationScheme;
})
.AddJwtBearer(options =>
{
    options.MapInboundClaims = false;

    options.TokenValidationParameters =
        new TokenValidationParameters
        {
            ValidateIssuer = true,
            ValidIssuer = builder.Configuration["Jwt:Emisor"],

            ValidateAudience = true,
            ValidAudience = builder.Configuration["Jwt:Audiencia"],

            ValidateIssuerSigningKey = true,
            IssuerSigningKey = new SymmetricSecurityKey(
                Encoding.UTF8.GetBytes(jwtClave)),

            ValidateLifetime = true,
            ClockSkew = TimeSpan.Zero,

            RoleClaimType = "role",
            NameClaimType = "name"
        };
});

builder.Services.AddAuthorization();
builder.Services.AddHealthChecks();
builder.Services.AddProblemDetails();
builder.Services.AddExceptionHandler<ManejadorGlobalExcepciones>();

builder.Services.AddRateLimiter(options =>
{
    options.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    options.AddPolicy("login", contexto =>
    {
        var cliente = contexto.Connection.RemoteIpAddress?.ToString() ?? "desconocido";
        return RateLimitPartition.GetFixedWindowLimiter(cliente, _ => new FixedWindowRateLimiterOptions
        {
            PermitLimit = 5,
            Window = TimeSpan.FromMinutes(1),
            QueueLimit = 0
        });
    });
});

var origenes = builder.Configuration.GetSection("Cors:Origenes").Get<string[]>() ?? [];
builder.Services.AddCors(options => options.AddPolicy("Catalogo", politica => politica
    .WithOrigins(origenes).AllowAnyHeader().AllowAnyMethod()
    .WithExposedHeaders("X-Correlation-Id")));

builder.Services.Configure<ForwardedHeadersOptions>(options =>
{
    options.ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto;
    var redes = builder.Configuration.GetSection("ProxyConfiable:Redes").Get<string[]>() ?? [];
    foreach (var red in redes) options.KnownIPNetworks.Add(IPNetwork.Parse(red));
});
var app = builder.Build();

// En Compose se aplican las migraciones al iniciar, después de que MySQL esté listo.
if (app.Configuration.GetValue<bool>("Database:AutoMigrate"))
{
    using var scope = app.Services.CreateScope();
    var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
    await db.Database.MigrateAsync();
}

// Se configura desde secretos o variables de entorno. Nunca se guarda una contraseña en Git.
var adminEmail = app.Configuration["Admin:Email"]?.Trim();
var adminPassword = app.Configuration["Admin:Password"];
if (!string.IsNullOrWhiteSpace(adminEmail) && !string.IsNullOrWhiteSpace(adminPassword))
{
    using var scope = app.Services.CreateScope();
    var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
    if (!await db.Usuarios.AnyAsync(u => u.Rol == "Administrador"))
    {
        if (await db.Usuarios.AnyAsync(u => u.Email == adminEmail))
            throw new InvalidOperationException("Admin:Email ya existe como usuario. Elija otro correo o revise el rol en la base de datos.");
        if (adminPassword.Length < 8) throw new InvalidOperationException("La contraseña inicial requiere 8 caracteres o más.");
        var admin = new Usuario { Nombre = "Administrador", Email = adminEmail, Rol = "Administrador" };
        var hasher = scope.ServiceProvider.GetRequiredService<IPasswordHasher<Usuario>>();
        admin.PasswordHash = hasher.HashPassword(admin, adminPassword);
        db.Usuarios.Add(admin);
        await db.SaveChangesAsync();
        app.Logger.LogInformation("Se creó el administrador inicial");
    }
}

app.UseForwardedHeaders();
app.UseMiddleware<ContextoPeticionMiddleware>();
app.UseExceptionHandler();

if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();

    app.UseSwaggerUI(options =>
    {
        options.SwaggerEndpoint("/openapi/v1.json", "v1");
        options.EnablePersistAuthorization();
    });
}

if (!string.IsNullOrEmpty(app.Configuration["https_port"]))
    app.UseHttpsRedirection();

app.UseRouting();
app.UseCors("Catalogo");
app.UseRateLimiter();

app.UseAuthentication();
app.UseAuthorization();

app.MapControllers();
app.MapHealthChecks("/health").AllowAnonymous().DisableRateLimiting();


app.Run();
