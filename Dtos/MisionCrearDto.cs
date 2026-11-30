using System.ComponentModel.DataAnnotations;
namespace CatalogoGalactico.Dtos;

public class MisionCrearDto
{
    [Required, StringLength(100)]
    public string Nombre { get; set; } = string.Empty;
    [Required, StringLength(500)]
    public string Descripcion { get; set; } = string.Empty;
}
