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
