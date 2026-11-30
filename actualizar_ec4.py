"""Actualiza CatalogoGalactico por partes. Ejecutar desde la raíz del repositorio."""
from pathlib import Path
import sys, re, json

if len(sys.argv) != 2 or sys.argv[1] not in ('1','2','3','4'):
    sys.exit('Uso: python actualizar_ec4.py 1 (o 2, 3, 4)')
parte = int(sys.argv[1]); root = Path.cwd(); changes = {}
if not (root/'CatalogoGalactico.csproj').is_file():
    sys.exit('Ejecuta desde la carpeta que contiene CatalogoGalactico.csproj.')

def read(p):
    return changes[p] if p in changes else (root/p).read_text(encoding='utf-8-sig')
def replace(p, old, new):
    s=read(p)
    if s.count(old)!=1: raise ValueError(f'{p}: se esperaba exactamente una coincidencia de {old[:90]!r}. No se escribió ningún archivo de esta parte.')
    changes[p]=s.replace(old,new,1)
def new(p,s):
    if (root/p).exists(): raise ValueError(f'{p} ya existe; no se sobrescribirá.')
    changes[p]=s.strip()+'\n'
def append(p,s): changes[p]=read(p).rstrip()+'\n'+s.strip()+'\n'
def insert_end(p,s):
    v=read(p); i=v.rfind('}'); changes[p]=v[:i]+s+'\n'+v[i:]
def config(fn):
    p='appsettings.json'; d=json.loads(read(p)); fn(d); changes[p]=json.dumps(d,indent=2,ensure_ascii=False)+'\n'

if parte==1:
    replace('Models/Usuario.cs','public string PasswordHash { get; set; } = string.Empty;', '''public string PasswordHash { get; set; } = string.Empty;

    public string Rol { get; set; } = "Usuario";''')
    replace('Data/AppDbContext.cs','public DbSet<Arma> Armas => Set<Arma>();','''public DbSet<Arma> Armas => Set<Arma>();
    public DbSet<Mision> Misiones => Set<Mision>();''')
    replace('Data/AppDbContext.cs','modelBuilder.Entity<Usuario>(e =>','''modelBuilder.Entity<Mision>(e =>
        {
            e.Property(m => m.Nombre).IsRequired().HasMaxLength(100);
            e.Property(m => m.Descripcion).IsRequired().HasMaxLength(500);
            e.HasOne<Usuario>().WithMany().HasForeignKey(m => m.UsuarioId)
                .OnDelete(DeleteBehavior.Restrict);
        });

        modelBuilder.Entity<Usuario>(e =>''')
    replace('Data/AppDbContext.cs','e.Property(u => u.PasswordHash)','''e.Property(u => u.Rol).IsRequired().HasMaxLength(30).HasDefaultValue("Usuario");

            e.Property(u => u.PasswordHash)''')
    replace('Services/TokenService.cs','new Claim("name", usuario.Nombre)','new Claim("name", usuario.Nombre),\n                new Claim("role", usuario.Rol)')
    replace('Program.cs','NameClaimType = "name"','RoleClaimType = "role",\n            NameClaimType = "name"')
    replace('Program.cs','builder.Services.AddScoped<ICardService, CardService>();','builder.Services.AddScoped<ICardService, CardService>();\nbuilder.Services.AddScoped<IMisionService, MisionService>();')
    replace('Controllers/UsuariosController.cs','[Authorize]','[Authorize(Roles = "Administrador")]')
    # Los catálogos globales solo los modifica el administrador. Lecturas conservan [Authorize].
    for p in ('Personajes','Cartas','Armas','Eventos'):
        path=f'Controllers/{p}Controller.cs'; v=read(path)
        changes[path]=re.sub(r'(?m)^(\s*)(\[Http(?:Post|Put|Delete)(?:\([^\n]*\))?\])',lambda m:m.group(1)+'[Authorize(Roles = "Administrador")]\n'+m.group(1).lstrip('\n')+m.group(2),v)
    replace('Dtos/PersonajeDto.cs','    public string UbicacionSecreta { get; set; } = string.Empty;','')
    replace('Services/PersonajeService.cs','''FuerzaSensitivo = personaje.FuerzaSensitivo,
        UbicacionSecreta = _proteccionService.Descifrar(
            personaje.UbicacionSecretaCifrada
        )''','FuerzaSensitivo = personaje.FuerzaSensitivo')
    insert_end('Services/PersonajeService.cs','''
    public async Task<string?> ObtenerUbicacionSecretaAsync(int id)
    {
        var personaje = await _db.Personajes.AsNoTracking().FirstOrDefaultAsync(p => p.Id == id);
        return personaje == null ? null : _proteccionService.Descifrar(personaje.UbicacionSecretaCifrada);
    }''')
    insert_end('Services/IPersonajeService.cs','    Task<string?> ObtenerUbicacionSecretaAsync(int id);')
    insert_end('Controllers/PersonajesController.cs','''
    [Authorize(Roles = "Administrador")]
    [HttpGet("{id:int}/ubicacion-secreta")]
    public async Task<IActionResult> ObtenerUbicacionSecreta(int id)
    {
        var ubicacion = await _service.ObtenerUbicacionSecretaAsync(id);
        return ubicacion == null ? NotFound() : Ok(new { UbicacionSecreta = ubicacion });
    }''')
    new('Models/Mision.cs','''
namespace CatalogoGalactico.Models;

public class Mision
{
    public int Id { get; set; }
    public string Nombre { get; set; } = string.Empty;
    public string Descripcion { get; set; } = string.Empty;
    public int UsuarioId { get; set; }
}
''')
    new('Dtos/MisionCrearDto.cs','''
using System.ComponentModel.DataAnnotations;
namespace CatalogoGalactico.Dtos;

public class MisionCrearDto
{
    [Required, StringLength(100)]
    public string Nombre { get; set; } = string.Empty;
    [Required, StringLength(500)]
    public string Descripcion { get; set; } = string.Empty;
}
''')
    new('Dtos/MisionDto.cs','''
namespace CatalogoGalactico.Dtos;
public class MisionDto
{
    public int Id { get; set; }
    public string Nombre { get; set; } = string.Empty;
    public string Descripcion { get; set; } = string.Empty;
    public int UsuarioId { get; set; }
}
''')
    new('Services/IMisionService.cs','''
using CatalogoGalactico.Dtos;
using CatalogoGalactico.Models;
namespace CatalogoGalactico.Services;

public interface IMisionService
{
    Task<List<MisionDto>> ObtenerTodasAsync(int usuarioId, bool admin);
    Task<Mision?> BuscarAsync(int id);
    Task<MisionDto> CrearAsync(MisionCrearDto dto, int usuarioId);
    Task ActualizarAsync(Mision mision, MisionCrearDto dto);
    Task EliminarAsync(Mision mision);
}
''')
    new('Services/MisionService.cs','''
using CatalogoGalactico.Data;
using CatalogoGalactico.Dtos;
using CatalogoGalactico.Models;
using Microsoft.EntityFrameworkCore;
namespace CatalogoGalactico.Services;

public class MisionService : IMisionService
{
    private readonly AppDbContext _db;
    public MisionService(AppDbContext db) { _db = db; }

    public async Task<List<MisionDto>> ObtenerTodasAsync(int usuarioId, bool admin)
    {
        return await _db.Misiones.AsNoTracking()
            .Where(m => admin || m.UsuarioId == usuarioId)
            .Select(m => new MisionDto { Id = m.Id, Nombre = m.Nombre,
                Descripcion = m.Descripcion, UsuarioId = m.UsuarioId }).ToListAsync();
    }

    public Task<Mision?> BuscarAsync(int id) => _db.Misiones.FirstOrDefaultAsync(m => m.Id == id);

    public async Task<MisionDto> CrearAsync(MisionCrearDto dto, int usuarioId)
    {
        var mision = new Mision { Nombre = dto.Nombre, Descripcion = dto.Descripcion, UsuarioId = usuarioId };
        _db.Misiones.Add(mision);
        await _db.SaveChangesAsync();
        return new MisionDto { Id = mision.Id, Nombre = mision.Nombre,
            Descripcion = mision.Descripcion, UsuarioId = mision.UsuarioId };
    }

    public async Task ActualizarAsync(Mision mision, MisionCrearDto dto)
    {
        mision.Nombre = dto.Nombre;
        mision.Descripcion = dto.Descripcion;
        await _db.SaveChangesAsync();
    }

    public async Task EliminarAsync(Mision mision)
    {
        _db.Misiones.Remove(mision);
        await _db.SaveChangesAsync();
    }
}
''')
    new('Controllers/MisionesController.cs','''
using CatalogoGalactico.Dtos;
using CatalogoGalactico.Models;
using CatalogoGalactico.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
namespace CatalogoGalactico.Controllers;

[ApiController]
[Route("api/[controller]")]
[Authorize]
public class MisionesController : ControllerBase
{
    private readonly IMisionService _service;
    public MisionesController(IMisionService service) { _service = service; }

    private bool ObtenerUsuario(out int id) => int.TryParse(User.FindFirst("sub")?.Value, out id) && id > 0;
    private bool EsAdmin => User.IsInRole("Administrador");
    private bool PuedeAcceder(Mision mision, int id) => EsAdmin || mision.UsuarioId == id;

    [HttpGet]
    public async Task<IActionResult> ObtenerTodas()
    {
        if (!ObtenerUsuario(out int id)) return Forbid();
        return Ok(await _service.ObtenerTodasAsync(id, EsAdmin));
    }

    [HttpGet("{id:int}")]
    public async Task<IActionResult> ObtenerPorId(int id)
    {
        if (!ObtenerUsuario(out int usuarioId)) return Forbid();
        var mision = await _service.BuscarAsync(id);
        if (mision == null) return NotFound();
        if (!PuedeAcceder(mision, usuarioId)) return Forbid();
        return Ok(new MisionDto { Id = mision.Id, Nombre = mision.Nombre,
            Descripcion = mision.Descripcion, UsuarioId = mision.UsuarioId });
    }

    [HttpPost]
    public async Task<IActionResult> Crear(MisionCrearDto dto)
    {
        if (!ObtenerUsuario(out int id)) return Forbid();
        var mision = await _service.CrearAsync(dto, id);
        return CreatedAtAction(nameof(ObtenerPorId), new { id = mision.Id }, mision);
    }

    [HttpPut("{id:int}")]
    public async Task<IActionResult> Actualizar(int id, MisionCrearDto dto)
    {
        if (!ObtenerUsuario(out int usuarioId)) return Forbid();
        var mision = await _service.BuscarAsync(id);
        if (mision == null) return NotFound();
        if (!PuedeAcceder(mision, usuarioId)) return Forbid();
        await _service.ActualizarAsync(mision, dto);
        return NoContent();
    }

    [HttpDelete("{id:int}")]
    public async Task<IActionResult> Eliminar(int id)
    {
        if (!ObtenerUsuario(out int usuarioId)) return Forbid();
        var mision = await _service.BuscarAsync(id);
        if (mision == null) return NotFound();
        if (!PuedeAcceder(mision, usuarioId)) return Forbid();
        await _service.EliminarAsync(mision);
        return NoContent();
    }
}
''')

elif parte==2:
    replace('Controllers/AuthController.cs','[AllowAnonymous]','[AllowAnonymous]\n    [Microsoft.AspNetCore.RateLimiting.EnableRateLimiting("login")]')
    replace('Controllers/AuthController.cs','Nombre = User.FindFirst("name")?.Value','Nombre = User.FindFirst("name")?.Value,\n            Rol = User.FindFirst("role")?.Value')
    replace('Services/AuthService.cs','Nombre = usuario.Nombre','Nombre = usuario.Nombre,\n            Rol = usuario.Rol')
    replace('Program.cs','var builder = WebApplication.CreateBuilder(args);','''using System.Threading.RateLimiting;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.AspNetCore.HttpOverrides;
using IPNetwork = System.Net.IPNetwork;
var builder = WebApplication.CreateBuilder(args);''')
    replace('Program.cs','builder.Services.AddAuthorization();','''builder.Services.AddAuthorization();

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
});''')
    replace('Program.cs','var app = builder.Build();','''var app = builder.Build();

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
}''')
    replace('Program.cs','app.UseMiddleware<ContextoPeticionMiddleware>();','app.UseForwardedHeaders();\napp.UseMiddleware<ContextoPeticionMiddleware>();')
    replace('Program.cs','app.UseRouting();','app.UseRouting();\napp.UseCors("Catalogo");\napp.UseRateLimiter();')
    replace('Program.cs','app.UseHttpsRedirection();','if (!string.IsNullOrEmpty(app.Configuration["https_port"]))\n    app.UseHttpsRedirection();')
    replace('Program.cs','new MySqlServerVersion(new Version(26, 10, 0))','new MySqlServerVersion(Version.Parse(builder.Configuration["MySql:Version"] ?? "8.4.0"))')
    replace('Program.cs','?? throw new InvalidOperationException("Falta Jwt:Clave");','''?? throw new InvalidOperationException("Falta Jwt:Clave");
if (Encoding.UTF8.GetByteCount(jwtClave) < 32)
    throw new InvalidOperationException("Jwt:Clave debe tener al menos 32 bytes.");''')
    config(lambda d:d.update({'Cors':{'Origenes':['http://localhost:4200']},'MySql':{'Version':'8.4.0'}}))
    # Quitar usings repetidos de la versión original, sin modificar OpenAPI.
    p='Program.cs'; lines=read(p).splitlines(); seen=set(); out=[]
    for l in lines:
        if l.startswith('using ') and l.endswith(';') and l in seen: continue
        if l.startswith('using ') and l.endswith(';'): seen.add(l)
        out.append(l)
    changes[p]='\n'.join(out)+'\n'

elif parte==3:
    replace('Program.cs','builder.Services.AddAuthorization();','''builder.Services.AddAuthorization();
builder.Services.AddProblemDetails();
builder.Services.AddExceptionHandler<ManejadorGlobalExcepciones>();''')
    replace('Program.cs','app.UseMiddleware<ContextoPeticionMiddleware>();','app.UseMiddleware<ContextoPeticionMiddleware>();\napp.UseExceptionHandler();')
    replace('Middleware/ContextoPeticionMiddleware.cs','contexto.Response.Headers[CabeceraCorrelacion] = correlationId;','''contexto.Items["CorrelationId"] = correlationId;
        contexto.Response.OnStarting(() =>
        {
            contexto.Response.Headers[CabeceraCorrelacion] = correlationId;
            return Task.CompletedTask;
        });''')
    replace('Middleware/ContextoPeticionMiddleware.cs','''_logger.LogInformation(
                    "{Metodo} {Ruta} respondió {Estado} en {DuracionMs} ms (usuario {UsuarioId})",''','''_logger.Log(
                    contexto.Response.StatusCode == 403 ? LogLevel.Warning : LogLevel.Information,
                    "{Metodo} {Ruta} respondió {Estado} en {DuracionMs} ms (usuario {UsuarioId})",''')
    new('Middleware/ManejadorGlobalExcepciones.cs','''
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using MySqlConnector;
namespace CatalogoGalactico.Middleware;

public class ManejadorGlobalExcepciones : IExceptionHandler
{
    private readonly ILogger<ManejadorGlobalExcepciones> _logger;
    public ManejadorGlobalExcepciones(ILogger<ManejadorGlobalExcepciones> logger) { _logger = logger; }

    public async ValueTask<bool> TryHandleAsync(HttpContext contexto, Exception excepcion,
        CancellationToken cancelacion)
    {
        if (contexto.Response.HasStarted) return false;
        var conflicto = excepcion is DbUpdateConcurrencyException ||
            excepcion is DbUpdateException { InnerException: MySqlException { ErrorCode:
                MySqlErrorCode.DuplicateKeyEntry or MySqlErrorCode.RowIsReferenced2 or MySqlErrorCode.NoReferencedRow2 } };
        int estado = conflicto ? 409 : 500;
        _logger.Log(conflicto ? LogLevel.Warning : LogLevel.Error, excepcion,
            "Error en {Metodo} {Ruta}", contexto.Request.Method, contexto.Request.Path.Value);
        contexto.Response.StatusCode = estado;
        var problema = new ProblemDetails { Status = estado,
            Title = conflicto ? "Conflicto al guardar los datos" : "Ocurrió un error interno",
            Instance = contexto.Request.Path.Value };
        problema.Extensions["correlationId"] = contexto.Items["CorrelationId"]?.ToString();
        await contexto.Response.WriteAsJsonAsync(problema, options: null,
            contentType: "application/problem+json", cancellationToken: cancelacion);
        return true;
    }
}
''')
    # Serilog.AspNetCore incluye los sinks Console y File. Se conserva el appsettings existente.
    append('.gitignore','''# Archivos de ejecución y configuración privada
.env
.env.*
!.env.example''')

elif parte==4:
    replace('Program.cs','builder.Services.AddAuthorization();','builder.Services.AddAuthorization();\nbuilder.Services.AddHealthChecks();')
    replace('Program.cs','var app = builder.Build();','''var app = builder.Build();

// En Compose se aplican las migraciones al iniciar, después de que MySQL esté listo.
if (app.Configuration.GetValue<bool>("Database:AutoMigrate"))
{
    using var scope = app.Services.CreateScope();
    var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
    await db.Database.MigrateAsync();
}''')
    replace('Program.cs','app.MapControllers();','app.MapControllers();\napp.MapHealthChecks("/health").AllowAnonymous().DisableRateLimiting();')
    new('Dockerfile','''
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY CatalogoGalactico.csproj ./
RUN dotnet restore
COPY . ./
RUN dotnet publish -c Release -o /app/publish --no-restore /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS final
WORKDIR /app
COPY --from=build /app/publish ./
RUN mkdir -p /app/logs && chown $APP_UID /app/logs
ENV ASPNETCORE_HTTP_PORTS=8080
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 \\
  CMD bash -c 'exec 3<>/dev/tcp/127.0.0.1/8080 && printf "GET /health HTTP/1.0\\r\\nHost: localhost\\r\\n\\r\\n" >&3 && grep -q Healthy <&3'
USER $APP_UID
ENTRYPOINT ["dotnet", "CatalogoGalactico.dll"]
''')
    new('.dockerignore','''
bin/
obj/
logs/
.git/
.vs/
.vscode/
.idea/
.env
.env.*
**/bin/
**/obj/
**/logs/
**/.env
**/.env.*
*.user
*.log
*.md
*.http
Dockerfile
.dockerignore
docker-compose*.yml
actualizar_ec4.py
''')
    new('.env.example','''
# Copiar a .env y llenar los valores. Nunca subir .env.
MYSQL_ROOT_PASSWORD=
MYSQL_PASSWORD=
Jwt__Clave=
Encryption__Key=
Admin__Email=
Admin__Password=
Cors__Origenes__0=http://localhost:4200
# Para docker run con MySQL externo (Compose reemplaza esta conexión):
ConnectionStrings__DefaultConnection=
MySql__Version=8.4.0
''')
    new('docker-compose.yml','''
services:
  db:
    image: mysql:8.4
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD:?Falta MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: catalogo_galactico
      MYSQL_USER: catalogo_user
      MYSQL_PASSWORD: ${MYSQL_PASSWORD:?Falta MYSQL_PASSWORD}
    ports:
      - "127.0.0.1:3307:3306"
    volumes:
      - mysql_data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "--silent"]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 20s
  api:
    build: .
    image: catalogogalactico:1.0
    restart: unless-stopped
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "8080:8080"
    environment:
      ASPNETCORE_ENVIRONMENT: Production
      ConnectionStrings__DefaultConnection: "Server=db;Port=3306;Database=catalogo_galactico;User=catalogo_user;Password=${MYSQL_PASSWORD}"
      Database__AutoMigrate: "true"
      MySql__Version: "8.4.0"
      Jwt__Clave: ${Jwt__Clave:?Falta Jwt__Clave}
      Encryption__Key: ${Encryption__Key:?Falta Encryption__Key}
      Admin__Email: ${Admin__Email:?Falta Admin__Email}
      Admin__Password: ${Admin__Password:?Falta Admin__Password}
      Cors__Origenes__0: ${Cors__Origenes__0:?Falta Cors__Origenes__0}
    volumes:
      - api_logs:/app/logs
volumes:
  mysql_data:
  api_logs:
''')
    new('informe.md','''
# Catálogo Galáctico — EC4

## 1. Seguridad

| Riesgo identificado en la versión inicial | Corrección propuesta en EC4 |
|---|---|
| Cualquier usuario autenticado podía modificar el catálogo y crear usuarios. | Roles Usuario/Administrador; escritura del catálogo y alta de cuentas reservadas al administrador. |
| Login sin límite de intentos. | Cinco solicitudes por IP y por minuto, respuesta 429 al superar el límite. |
| La ubicación secreta se descifraba y devolvía en PersonajeDto a todos los autenticados. | Retirada del DTO general; consulta dedicada solo para Administrador. |

Las misiones guardan UsuarioId obtenido del JWT (sub), no del JSON. Se filtra el listado y se verifica el dueño o rol Administrador al consultar, modificar y eliminar por ID.

## 2. Autenticación y autorización

PasswordHasher almacena hashes; JWT contiene sub y role. CORS acepta los orígenes configurados. Completar la última columna tras ejecutar las pruebas.

| Prueba | Esperado | Observado |
|---|---|---|
| POST /api/auth/login, credenciales válidas | 200 | Pendiente |
| GET /api/personajes/1/ubicacion-secreta, sin token | 401 | Pendiente |
| Misma ruta, token Usuario | 403 | Pendiente |
| Misma ruta, token Administrador | 200 | Pendiente |
| GET misión ajena con token Usuario | 403 | Pendiente |
| Sexto login en un minuto (misma IP) | 429 | Pendiente |

## 3. Logs y errores

Serilog: consola y archivo diario. La respuesta incluye X-Correlation-Id. Los 403 se registran como Warning con ruta. Las excepciones se registran completas en el servidor; la API devuelve ProblemDetails sin pila.

Fragmento REAL del log: [pegar después de ejecutar]. Explicar hora, nivel, cid, IP, agente, huella, método, ruta, estado, duración y usuario.

## 4. Docker y Render

Imagen pública: [pendiente]. URL Render /health: [pendiente]. Resultado docker compose y docker run: [pendiente]. Cualquier error o punto no completado: [anotar mensaje exacto]. No declarar pruebas que no se ejecutaron.
''')
    append('USO_DE_IA.md','''
## EC4 — apoyo adicional
Se utilizó ChatGPT para comparar el código del docente con el proyecto, identificar riesgos y proponer modificaciones por partes. La revisión, ejecución y comprobación de cada cambio y las evidencias del informe deben realizarse localmente.''')

for p,s in changes.items():
    target=root/p; target.parent.mkdir(parents=True,exist_ok=True); target.write_text(s,encoding='utf-8')
    print('Modificado:',p)
print(f'Parte {parte} aplicada. Revisa git diff y ejecuta dotnet build. No se hicieron commits automáticamente.')
