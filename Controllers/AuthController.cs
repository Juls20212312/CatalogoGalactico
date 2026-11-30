using CatalogoGalactico.Dtos;
using CatalogoGalactico.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace CatalogoGalactico.Controllers;

[ApiController]
[Route("api/[controller]")]
public class AuthController : ControllerBase
{
    private readonly IAuthService _service;

    public AuthController(IAuthService service)
    {
        _service = service;
    }

    [AllowAnonymous]
    [Microsoft.AspNetCore.RateLimiting.EnableRateLimiting("login")]
    [HttpPost("login")]
    public async Task<IActionResult> Login(LoginDto dto)
    {
        var resultado = await _service.LoginAsync(dto);

        if (resultado is null)
        {
            return Unauthorized(new
            {
                mensaje = "Credenciales incorrectas"
            });
        }

        return Ok(resultado);
    }

    [Authorize]
    [HttpGet("perfil")]
    public IActionResult Perfil()
    {
        return Ok(new
        {
            Id = User.FindFirst("sub")?.Value,
            Nombre = User.FindFirst("name")?.Value,
            Rol = User.FindFirst("role")?.Value
        });
    }
}