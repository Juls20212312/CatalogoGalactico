# Catálogo Galáctico — EC4

API REST desarrollada con C# y ASP.NET Core (.NET 10), inspirada en el universo de Star Wars. Utiliza controladores, DTOs, servicios, Entity Framework Core y MySQL.

## Funcionalidades

- Administración de personajes, cartas, armas y eventos galácticos.
- Filtros de personajes, ranking por poder efectivo, MVP y simulación de batallas.
- Asignación de armas con reglas de compatibilidad y bonificaciones de poder.
- Control de las muertes registradas en eventos para evitar participaciones posteriores incompatibles.
- Misiones asociadas a un usuario propietario.

## Tecnologías

C# / .NET 10, ASP.NET Core Web API, Entity Framework Core, Pomelo MySQL, MySQL 8.4 (Docker), Swagger / OpenAPI, ASP.NET Core Identity PasswordHasher, JWT, AES-GCM, Serilog, Docker, Docker Compose y Render.

## Seguridad (EC4)

- Contraseñas almacenadas mediante hash con `PasswordHasher<Usuario>`.
- Login mediante JWT firmado con HMAC-SHA256, claims de identidad y rol, y expiración de 30 minutos.
- Roles `Usuario` y `Administrador`. Las operaciones de escritura del catálogo y la creación de usuarios requieren el rol administrador.
- Las misiones se crean con el propietario obtenido del claim `sub`; únicamente el propietario o un administrador puede consultar, modificar o eliminar una misión. El listado se filtra según los permisos.
- La ubicación secreta de personajes se cifra con AES-GCM y se consulta únicamente por el endpoint autorizado para administradores.
- El login admite cinco solicitudes por minuto por IP. CORS utiliza los orígenes de la configuración.
- Serilog registra en consola y archivo con rotación diaria, identificador de correlación, huella del cliente, duración y estado HTTP. Los 403 se registran como Warning.
- El manejador global devuelve ProblemDetails sin exponer la pila de llamadas.

## Cambios implementados en la EC4 (respecto a `c49dd4b`)

La EC4 conserva las funcionalidades previas de personajes, cartas, eventos y armas. Se trabajó sobre la rama `ec4` a partir del proyecto existente, siguiendo el modelo de BackofficeApi. El siguiente inventario documenta los archivos nuevos y modificados de las cuatro partes. [Comparación de código en GitHub](https://github.com/Juls20212312/CatalogoGalactico/compare/c49dd4b...ec4).

### Parte 1 — Seguridad y recursos con propietario

Commit principal: `fdcd60e`.

| Archivo | Cambio | Motivo |
|---|---|---|
| `Models/Usuario.cs` | Se agregó `Rol`, inicialmente `Usuario`. | Diferenciar permisos sin permitir que el DTO de registro elija el rol. |
| `Models/Mision.cs` | Nuevo modelo con Id, Nombre, Descripcion y UsuarioId. | Tener un recurso asociado a su propietario. |
| `Data/AppDbContext.cs` | Nuevo DbSet de misiones; relación Usuario–Mision 1:N, FK UsuarioId, borrado Restrict, nombre de 100 caracteres, descripción de 500 y rol de 30 con valor predeterminado Usuario. | Persistencia y consistencia de los datos. |
| `Dtos/MisionCrearDto.cs` | Nuevo DTO con Nombre y Descripcion obligatorios, longitudes máximas 100 y 500. No recibe UsuarioId. | Validar entradas y evitar que el cliente asigne el dueño. |
| `Dtos/MisionDto.cs` | Nuevo DTO de salida con Id, Nombre, Descripcion y UsuarioId. | Devolver la representación de una misión. |
| `Services/IMisionService.cs` | Nueva interfaz de listado, búsqueda, creación, actualización y eliminación. | Separar contrato e implementación. |
| `Services/MisionService.cs` | Nuevo CRUD con EF Core; listado filtrado por propietario o administrador, creación con ID de usuario autenticado. | Gestionar las misiones y evitar exposición por el listado. |
| `Controllers/MisionesController.cs` | Nuevo controlador protegido con `[Authorize]`; extrae `sub`, verifica rol y propiedad, devuelve 403 si no tiene permiso. | Control de acceso por recurso en GET, PUT y DELETE. |
| `Controllers/UsuariosController.cs` | Se cambió `[Authorize]` por `[Authorize(Roles = "Administrador")]`. | Solo administradores pueden crear usuarios. |
| `Controllers/PersonajesController.cs` | Escrituras reservadas al administrador y nueva ruta GET `/{id}/ubicacion-secreta` exclusiva del administrador. | Proteger el catálogo y los datos sensibles. |
| `Controllers/CartasController.cs` | Se agregaron restricciones de rol a POST, PUT y DELETE. | Proteger cambios del catálogo. |
| `Controllers/ArmasController.cs` | Se agregaron restricciones de rol a las escrituras, incluidas asignación y desasignación de armas y sus rutas alternativas. | Evitar cambios no autorizados. |
| `Controllers/EventosController.cs` | Se restringieron POST, PUT y DELETE al administrador, incluida la simulación POST. | Restringir las operaciones del catálogo. |
| `Dtos/PersonajeDto.cs` | Se retiró `UbicacionSecreta` del DTO general. | Evitar exposición de información sensible. |
| `Services/IPersonajeService.cs` | Se agregó `ObtenerUbicacionSecretaAsync(int id)`. | Separar la consulta sensible. |
| `Services/PersonajeService.cs` | El mapeo general ya no descifra la ubicación; el nuevo método la descifra únicamente para la ruta restringida. | Mantener el cifrado AES-GCM existente y limitar la exposición. |
| `Services/TokenService.cs` | Se agregó el claim `role` con el rol almacenado. | Representar permisos en el JWT firmado. |
| `Program.cs` | Registro scoped de `IMisionService` y `RoleClaimType = "role"`. | Inyección de dependencias y reconocimiento del rol por ASP.NET Core. |

La comprobación principal en `MisionesController` es:

```csharp
private bool ObtenerUsuario(out int id) => int.TryParse(User.FindFirst("sub")?.Value, out id) && id > 0;
private bool EsAdmin => User.IsInRole("Administrador");
private bool PuedeAcceder(Mision mision, int id) => EsAdmin || mision.UsuarioId == id;
```

El propietario se obtiene del JWT validado y se asigna al crear la misión. Al consultar, modificar o eliminar, primero se busca el recurso y después se comprueba el permiso. Si no existe se devuelve 404; si existe y el usuario no tiene permiso, 403. La lista utiliza el filtro `admin || m.UsuarioId == usuarioId`.

**Migraciones agregadas:**

| Archivo | Cambio |
|---|---|
| `Migrations/20261130000928_SeguridadEC4.cs` | Primera migración generada antes de aplicar las modificaciones; `Up` y `Down` están vacíos. Se conserva porque ya fue aplicada. |
| `Migrations/20261130000928_SeguridadEC4.Designer.cs` | Metadatos generados por EF de la primera migración. |
| `Migrations/20261130001844_RolesYMisionesEC4.cs` | Agrega Rol a Usuarios, crea Misiones con FK e índice de UsuarioId; Down revierte esos cambios. |
| `Migrations/20261130001844_RolesYMisionesEC4.Designer.cs` | Metadatos de la migración efectiva. |
| `Migrations/AppDbContextModelSnapshot.cs` | Actualización de la representación del modelo de EF Core. |

### Parte 2 — Autenticación y autorización

Commit: `24e2b2a`.

| Archivo | Cambio |
|---|---|
| `Controllers/AuthController.cs` | Se agregó `[EnableRateLimiting("login")]` y el rol al endpoint de perfil. El login sigue siendo anónimo. |
| `Services/AuthService.cs` | La respuesta de login incluye `Rol`; se conserva la verificación de contraseña por `PasswordHasher`. |
| `Program.cs` | Política login de ventana fija por IP, 5 peticiones/minuto, sin cola, código 429. CORS `Catalogo` con orígenes configurables y exposición de `X-Correlation-Id`. Forwarded Headers con redes de proxy confiables configurables; validación de clave JWT de al menos 32 bytes UTF-8; creación del primer administrador con hash y secretos; versión MySQL configurable; HTTPS condicional y eliminación de imports duplicados. |
| `appsettings.json` | Se incorporaron `Cors:Origenes` y `MySql:Version`; se mantuvieron los parámetros de JWT (30 minutos) y Serilog. |

La autenticación JWT y el hash ya existían en la versión anterior. La EC4 amplía su funcionamiento mediante roles, autorización por recurso y protección del login. El administrador inicial solo se crea si no existe otro administrador y se proporcionan `Admin:Email` y `Admin:Password`; un correo ya registrado como usuario común se rechaza. La contraseña inicial debe tener al menos ocho caracteres.

### Parte 3 — Logs y errores

Commit: `d77e9f5`.

| Archivo | Cambio |
|---|---|
| `Middleware/ContextoPeticionMiddleware.cs` | Se guarda el CID en `HttpContext.Items`, se agrega la cabecera con `Response.OnStarting` y se selecciona Warning para 403; conserva GUID abreviado, huella SHA-256 de IP y User Agent, cronómetro y registro de inicio/fin. |
| `Middleware/ManejadorGlobalExcepciones.cs` | Nuevo `IExceptionHandler`; clasifica conflictos específicos de EF/MySQL como 409 y otros errores como 500, registra la excepción y devuelve `application/problem+json` con estado, título, ruta y correlationId, sin la pila de llamadas. |
| `Program.cs` | Registra `AddProblemDetails`, `AddExceptionHandler<ManejadorGlobalExcepciones>` y activa `UseExceptionHandler` después del middleware de contexto. |
| `.gitignore` | Se añadieron `.env` y `.env.*`, con excepción de `.env.example`. Los logs, bin y obj ya estaban excluidos. |

Serilog ya estaba configurado para consola y archivo diario con retención de 14 archivos. El cambio principal fue registrar accesos denegados como advertencias y vincular los errores con su correlación. Ejemplo real abreviado:

```text
2026-11-30 16:47:28.905 INF cid=8ba77f02 ip=::1 ua=[Mozilla/5.0 …]
  huella=0ad6a98ea917 Iniciando GET /api/Misiones/2
2026-11-30 16:47:28.937 WRN cid=8ba77f02 ip=::1 ua=[Mozilla/5.0 …]
  huella=0ad6a98ea917 GET /api/Misiones/2 respondió 403 en 32 ms (usuario 54)
```

### Parte 4 — Docker y Render

Commit: `199fd2a`.

| Archivo | Cambio |
|---|---|
| `Program.cs` | `AddHealthChecks`, `MapHealthChecks("/health")` anónimo y sin límite de peticiones; migraciones de arranque opcionales mediante `Database:AutoMigrate`, antes de crear el administrador. |
| `Dockerfile` | Nuevo archivo multi-stage: SDK 10 para restore y publish, runtime ASP.NET 10 para ejecutar DLL, puerto 8080, carpeta de logs con permisos, HEALTHCHECK y usuario sin privilegios root. |
| `.dockerignore` | Nuevo archivo que excluye secretos, bin, obj, logs, Git, documentación Markdown, archivos HTTP y script de actualización del contexto de construcción. |
| `.env.example` | Nueva plantilla sin valores secretos reales, con variables de MySQL, JWT, AES-GCM, administrador y CORS. |
| `docker-compose.yml` | Nuevos servicios `api` y `db` (MySQL 8.4); red interna, puerto 8080, MySQL en 127.0.0.1:3307, healthchecks, dependencia de MySQL saludable y volúmenes persistentes `mysql_data` y `api_logs`. |

Se publicó la imagen `julieta202/catalogogalactico:1.0` y se desplegó en Render. Se corrigió el fallo inicial de arranque configurando `ConnectionStrings__DefaultConnection`. En Render se desactivaron las migraciones y no se configuró administrador de arranque porque no hay MySQL remoto. Solo se verificó la salud básica de la aplicación en ese entorno.

### Documentación y archivos auxiliares

| Archivo | Cambio |
|---|---|
| `informe.md` | Nuevo informe con los tres riesgos, correcciones, resultados HTTP, log real, despliegue y limitaciones. |
| `Evidencias_EC4.pdf` | Nuevo anexo con capturas de las pruebas y despliegue. |
| `USO_DE_IA.md` | Se agregó la declaración de apoyo de ChatGPT durante la EC4. |
| `actualizar_ec4.py` | Script auxiliar versionado para aplicar los cambios por etapas; no forma parte del runtime ni se necesita para ejecutar el proyecto terminado. |

El código de catálogo original, el hash de contraseñas, AES-GCM, el registro inicial de Serilog y la estructura Controller/Service/DTO se conservaron. No se requiere ejecutar nuevamente el script para instalar la rama final.

## Ejecutar localmente (sin Docker)

Requisitos: .NET SDK 10, MySQL y la herramienta `dotnet ef` compatible con EF Core 9.

Clonar la rama de entrega:

```powershell
git clone -b ec4 https://github.com/Juls20212312/CatalogoGalactico.git
cd CatalogoGalactico
dotnet restore
```

Configurar Secret Manager con valores propios (los siguientes valores entre marcadores son ejemplos, no credenciales válidas):

```powershell
dotnet user-secrets set "ConnectionStrings:DefaultConnection" "Server=localhost;Port=3306;Database=catalogo_galactico;User=TU_USUARIO;Password=TU_CLAVE"
dotnet user-secrets set "Admin:Email" "admin@galactico.local"
dotnet user-secrets set "Admin:Password" "TU_CONTRASENA_SEGURA"
```

Generar claves aleatorias independientes para JWT y cifrado:

```powershell
function NuevaClave {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    [Convert]::ToBase64String($bytes)
}
dotnet user-secrets set "Jwt:Clave" (NuevaClave)
dotnet user-secrets set "Encryption:Key" (NuevaClave)
```

Estas claves se generan para una instalación nueva. En una base existente se debe conservar la clave de cifrado original para recuperar los datos cifrados.

Configurar `MySql:Version` según la versión del servidor local si difiere del valor de `appsettings.json`. El administrador inicial se configura mediante los secretos indicados; no se restablece automáticamente la contraseña de un administrador existente.

```powershell
$env:ASPNETCORE_ENVIRONMENT = "Development"
dotnet ef database update --context AppDbContext
dotnet build
dotnet run --launch-profile http
```

Swagger: <http://localhost:5253/swagger>.

Las migraciones existentes incluyen `Inicial`, `SistemaArmas`, `ProteccionDatos`, `SeguridadEC4` (sin cambios de esquema) y `RolesYMisionesEC4`. Esta última agrega los roles y las misiones.

## Ejecutar con Docker Compose

Requisitos: Docker Desktop o Docker Engine con Docker Compose.

```powershell
Copy-Item .env.example .env
```

Completar `.env` con valores propios: `MYSQL_ROOT_PASSWORD`, `MYSQL_PASSWORD`, `Jwt__Clave`, `Encryption__Key`, `Admin__Email`, `Admin__Password` y `Cors__Origenes__0`. La clave AES-GCM debe representar 32 bytes codificados en Base64. Compose configura la conexión a MySQL mediante el servicio `db`.

```powershell
docker compose up --build -d
docker compose ps
Invoke-WebRequest -Uri http://localhost:8080/health -UseBasicParsing
```

- API: puerto 8080; MySQL: puerto local 3307, interno 3306.
- Compose espera que MySQL esté saludable antes de iniciar la API y aplica las migraciones automáticamente.
- Los volúmenes `mysql_data` y `api_logs` conservan los datos y registros.
- Swagger se habilita en Development; Docker Compose utiliza Production.
- `.env` y `logs/` se excluyen de Git. No publicar contraseñas, claves ni tokens.

## Endpoints principales de la EC4

| Método y ruta | Acceso |
|---|---|
| POST `/api/Auth/login` | Anónimo, sujeto a Rate Limiting |
| GET `/api/Auth/perfil` | Autenticado |
| POST `/api/Usuarios` | Administrador |
| GET `/api/Misiones` | Autenticado, listado según permisos |
| POST `/api/Misiones` | Autenticado, crea una misión propia |
| GET / PUT / DELETE `/api/Misiones/{id}` | Propietario o administrador |
| GET `/api/Personajes/{id}/ubicacion-secreta` | Administrador |
| GET `/health` | Anónimo |

Para probar las rutas protegidas en Swagger, iniciar sesión y pegar el JWT en **Authorize** (sin el prefijo `Bearer`). Sin token válido se devuelve 401; con token válido pero sin permisos, 403.

## Pruebas funcionales de la EC4

Las siguientes verificaciones se realizaron manualmente el 30/11/2026 en Swagger, PowerShell y Docker. Las capturas se incluyen en [Evidencias_EC4.pdf](Evidencias_EC4.pdf).

| Prueba | Petición / comprobación | Resultado observado |
|---|---|---|
| Login administrador | POST `/api/Auth/login` | 200; rol Administrador |
| Registro de usuario común por administrador | POST `/api/Usuarios` | 201 |
| Crear misión del administrador | POST `/api/Misiones` | 201; misión 2, dueño 52 |
| Acceso sin token | GET `/api/Misiones/2` | 401 |
| Login usuario común | POST `/api/Auth/login` | 200; rol Usuario |
| Acceso a misión ajena | GET `/api/Misiones/2` como usuario 54 | 403 |
| Creación de misión propia | POST `/api/Misiones` como usuario 54 | 201; misión 3, dueño 54 |
| Consulta de misión propia | GET `/api/Misiones/3` como usuario 54 | 200 |
| Administrador consulta misión ajena | GET `/api/Misiones/3` como administrador 52 | 200 |
| Límite de login | POST `/api/Auth/login` repetido | 429 |
| Serilog | Registro del acceso denegado | Warning 403; CID `8ba77f02`; 32 ms |
| ProblemDetails | Excepción temporal en desarrollo | 500; CID `d2ad66fa`; sin pila en respuesta |
| Docker Compose | `docker compose ps` | API y MySQL healthy |
| Salud local | GET `http://localhost:8080/health` | 200 Healthy |
| Imagen pública | `docker pull` sin sesión | Descarga correcta, etiqueta 1.0 |
| Render | GET `https://catalogogalactico.onrender.com/health` | 200 Healthy; servicio Live |

### Reproducir las pruebas

Las pruebas se pueden reproducir desde Swagger. El archivo histórico `Pruebas.http` corresponde a la Minimal API anterior y no está actualizado para las rutas y la autorización de la EC4.

1. Iniciar la API con `dotnet run --launch-profile http` y abrir <http://localhost:5253/swagger>.
2. Iniciar sesión con el administrador configurado localmente, copiar el JWT y autorizarlo en Swagger. Crear un usuario común y una misión; anotar el ID devuelto.
3. Cerrar la autorización y consultar la misión: debe responder 401. Iniciar sesión como el usuario común, autorizar su token y consultar la misma misión: debe responder 403.
4. Crear otra misión como usuario común y consultar su ID: debe responder 200. Autorizar de nuevo al administrador y consultar esa misión: debe responder 200.
5. Buscar el 403 en el archivo de logs y comparar el identificador con `X-Correlation-Id` de Swagger:

```powershell
Select-String -Path .\logs\*.log -Pattern "respondió 403" | Select-Object -Last 1
```

6. En una ventana de un minuto sin solicitudes previas de login, enviar seis solicitudes al login con credenciales incorrectas. Se espera 401 en las primeras cinco y 429 en la sexta. Ejecutar esta prueba al final para no bloquear los logins anteriores.
7. Comprobar Docker y Render:

```powershell
docker compose ps
Invoke-WebRequest -Uri http://localhost:8080/health -UseBasicParsing
Invoke-WebRequest -Uri https://catalogogalactico.onrender.com/health -UseBasicParsing
```

Los IDs de misiones y usuarios de las evidencias pertenecen a la base local usada en la prueba; en otra instalación serán distintos. El endpoint temporal `/diagnostico/error` utilizado para verificar ProblemDetails fue retirado; no es una ruta de producción. La comprobación específica de CORS y las pruebas PUT/DELETE de misiones quedan como comprobaciones adicionales pendientes, no como resultados ejecutados. No se incluyen credenciales ni tokens reales.

## Despliegue

- Imagen pública: [julieta202/catalogogalactico:1.0](https://hub.docker.com/r/julieta202/catalogogalactico).
- Servicio Render: <https://catalogogalactico.onrender.com>.
- Health Check: <https://catalogogalactico.onrender.com/health>.

El despliegue de Render verifica el arranque de la API y `/health` (200 OK). No tiene una base MySQL remota configurada; los endpoints que dependen de ella se prueban en local o con Docker Compose. El health check básico no verifica la conexión a MySQL.

## Documentación de entrega

- [Informe EC4](informe.md): riesgos, correcciones, pruebas, logs, despliegue y limitaciones.
- [Evidencias EC4](Evidencias_EC4.pdf): anexo de capturas de las pruebas.
- [Declaración de uso de IA](USO_DE_IA.md).
