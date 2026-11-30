# Catálogo Galáctico — Informe EC4

**Tecnologías Web 1 | 30 de noviembre de 2026**  
Repositorio: [Juls20212312/CatalogoGalactico (rama ec4)](https://github.com/Juls20212312/CatalogoGalactico/tree/ec4)

## 1. Seguridad

| Riesgo de la versión inicial | Corrección implementada |
|---|---|
| Cualquier usuario autenticado podía modificar el catálogo y crear usuarios. | Roles `Usuario` y `Administrador`; operaciones de escritura del catálogo y creación de usuarios restringidas al administrador. |
| El login no tenía límite de intentos, facilitando ataques de fuerza bruta. | Rate Limiting por IP: cinco solicitudes por minuto, con respuesta 429 al superar el límite. |
| `PersonajeDto` devolvía la ubicación secreta descifrada a todos los usuarios autenticados. | Se retiró del DTO general y se creó una consulta exclusiva para el administrador. |

Se agregó `Mision` con `UsuarioId` como propietario. El ID se obtiene del claim `sub` del JWT, no del cuerpo de la petición. `MisionesController` permite consultar, modificar y eliminar una misión únicamente a su dueño o a un administrador; el listado se filtra por propietario para usuarios comunes. Se aplicó la migración `RolesYMisionesEC4` en MySQL.

## 2. Autenticación y autorización

`PasswordHasher<Usuario>` almacena y verifica el hash de las contraseñas. `TokenService` emite JWT con `sub` y `role`; `RoleClaimType = "role"` permite evaluar los roles con `[Authorize]`. CORS se configura mediante `Cors:Origenes` (local, Docker y Render), sin habilitar todos los orígenes. Los secretos se mantienen fuera del repositorio.

**Pruebas realizadas en Swagger (30/11/2026):**

| Petición y contexto | HTTP observado |
|---|---:|
| POST `/api/Auth/login` (administrador y usuario común) | 200 |
| POST `/api/Usuarios` (administrador) | 201 |
| GET `/api/Misiones/2` (sin token) | 401 |
| GET `/api/Misiones/2` (usuario 54, dueño distinto) | 403 |
| POST `/api/Misiones` (usuario 54; misión 3) | 201 |
| GET `/api/Misiones/3` (propietario 54) | 200 |
| GET `/api/Misiones/3` (administrador 52) | 200 |
| POST `/api/Auth/login` (límite superado) | 429 |

## 3. Logs y errores

Serilog escribe en consola y en archivos con rotación diaria (`logs/catalogogalactico-AAAAmmdd.log`). El middleware genera `X-Correlation-Id`, calcula la huella SHA-256 de IP y agente (12 caracteres hexadecimales) y registra duración, usuario y ruta. Las respuestas 403 se registran como Warning.

Fragmento real (agente de usuario abreviado con `…` para ahorrar espacio):

```text
2026-11-30 16:47:28.905 INF cid=8ba77f02 ip=::1 ua=[Mozilla/5.0 …]
  huella=0ad6a98ea917 Iniciando GET /api/Misiones/2
2026-11-30 16:47:28.937 WRN cid=8ba77f02 ip=::1 ua=[Mozilla/5.0 …]
  huella=0ad6a98ea917 GET /api/Misiones/2 respondió 403 en 32 ms (usuario 54)
```

Fecha y hora identifican el momento; `INF` y `WRN`, los niveles; `cid`, la misma petición; `ip` y `ua`, el cliente; `huella`, su identificador calculado; GET y la ruta, el recurso; 403, el resultado; 32 ms, la duración; 54, el usuario autenticado. La prueba temporal `/diagnostico/error` devolvió ProblemDetails con estado 500 y `correlationId=d2ad66fa`, sin pila de llamadas; el detalle técnico quedó en el log.

## 4. Docker y Render

Se construyó una imagen de dos etapas (.NET SDK/runtime), con `.dockerignore`, `.env.example` y Docker Compose para API y MySQL 8.4. Ambos servicios aparecen `healthy`; `/health` local respondió 200. La imagen se descargó sin sesión en Docker Hub y el servicio de Render quedó Live, con `/health` respondiendo 200 (`Healthy`).

- **Imagen pública:** [`julieta202/catalogogalactico:1.0`](https://hub.docker.com/r/julieta202/catalogogalactico).
- **URL:** <https://catalogogalactico.onrender.com/health>.

**Limitaciones:** Render no dispone de MySQL remoto; se desactivaron las migraciones de arranque y allí se comprobó solo `/health`, no los endpoints dependientes de la base. El primer despliegue falló por `Falta la cadena de conexión DefaultConnection`; se corrigió la configuración. No se registraron pruebas específicas de CORS por origen ni de modificación/eliminación de misiones. Las verificaciones funcionales de la API se realizaron en local.

**Commits EC4:** `fdcd60e` (seguridad), `24e2b2a` (autenticación), `d77e9f5` (logs), `199fd2a` (Docker). Se comprobó que `.env` y `logs/` están ignorados y sin archivos rastreados.
