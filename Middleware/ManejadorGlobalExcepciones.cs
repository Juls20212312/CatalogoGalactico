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
