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
