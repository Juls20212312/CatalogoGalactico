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
