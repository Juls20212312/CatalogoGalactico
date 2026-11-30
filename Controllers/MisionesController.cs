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
