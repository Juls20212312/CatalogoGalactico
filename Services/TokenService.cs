using System.Security.Claims;
using System.Text;
using CatalogoGalactico.Models;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;

namespace CatalogoGalactico.Services;

public interface ITokenService
{
    (string Token, DateTime Expira) Generar(Usuario usuario);
}

public class TokenService : ITokenService
{
    private readonly IConfiguration _configuracion;

    public TokenService(IConfiguration configuracion)
    {
        _configuracion = configuracion;
    }

    public (string Token, DateTime Expira) Generar(Usuario usuario)
    {
        var clave = _configuracion["Jwt:Clave"]
            ?? throw new InvalidOperationException("Falta Jwt:Clave");

        var minutos = _configuracion
            .GetValue<int>("Jwt:MinutosExpiracion");

        var expira = DateTime.UtcNow.AddMinutes(minutos);

        var descriptor = new SecurityTokenDescriptor
        {
            Subject = new ClaimsIdentity(new[]
            {
                new Claim("sub", usuario.Id.ToString()),
                new Claim("email", usuario.Email),
                new Claim("name", usuario.Nombre),
                new Claim("role", usuario.Rol)
            }),

            Expires = expira,
            Issuer = _configuracion["Jwt:Emisor"],
            Audience = _configuracion["Jwt:Audiencia"],

            SigningCredentials = new SigningCredentials(
                new SymmetricSecurityKey(
                    Encoding.UTF8.GetBytes(clave)),
                SecurityAlgorithms.HmacSha256)
        };

        var token = new JsonWebTokenHandler()
            .CreateToken(descriptor);

        return (token, expira);
    }
}