<div align="center">

# 🎁 Mary Detalles

Plataforma web de regalos personalizados.

[Proyecto](#el-proyecto) · [Equipo](#equipo) · [Arquitectura](#arquitectura) · [Instalación](#ejecución-local) · [Documentación](#documentación) · [Recursos](#diseño-y-planificación)

</div>

---

## El proyecto

La rama de la plataforma comercial incluye el sitio público y la gestión de productos, cotizaciones, cuentas, precios e historial. Las instrucciones de ejecución local y el contrato de integración están en [Plataforma comercial](docs/plataforma-comercial.md).

Mary Detalles busca facilitar la elección de regalos personalizados y conectar a sus clientes con el equipo de ventas. La plataforma reunirá el catálogo de productos, las opciones de personalización y las solicitudes de cotización en un solo lugar.

La primera versión contempla las siguientes funcionalidades.

- **Catálogo público** con categorías, filtros por ocasión, búsqueda por palabras clave, fotografías, precios orientativos y opciones de personalización.
- **Contacto por sucursal** mediante WhatsApp con mensajes prellenados y un formulario de cotización con validación y confirmación de recepción.
- **Área interna** para administradores y vendedores, con permisos diferenciados y gestión de productos por sucursal.
- **Control de operaciones** con aprobación administrativa de cambios de precio, eliminación lógica de productos y registro de las acciones de los usuarios internos.
- **Seguimiento comercial** con estados y observaciones de las solicitudes, además de administración de cuentas y roles.
- **Información del negocio** con productos destacados, ubicaciones, horarios y datos de contacto de ambas sucursales, en una interfaz adaptable a móviles y computadoras.

El precio final, la disponibilidad y la confirmación de pedidos se coordinarán directamente con el negocio. El registro de solicitudes corresponderá a los formularios enviados desde la plataforma. Los pagos electrónicos, el carrito de compras, la facturación electrónica y el inventario avanzado quedan para futuras etapas.

## Equipo

| Materia | Integrantes |
| --- | --- |
| Ingeniería de Software | Maria Fernanda Jovel Betanco |
| Ingeniería de Software | Stiven Alexander Palma |
| Diseño y Gestion Web | Maria Fernanda Lara Alonso |
| Diseño y Gestion Web | Lesthy Alina Loaisiga Lara |

## Tecnologías

| Área | Herramientas |
| --- | --- |
| Frontend | React · JavaScript · HTML · CSS · Vite |
| Backend y API | Python · Django · Django REST Framework (DRF) |
| Base de datos | PostgreSQL en producción y Docker · SQLite para desarrollo sin Docker |
| Autenticación | Django · JWT para la API |
| Fotografías de productos y sucursales | Supabase Storage en producción, cuando está configurado |
| Documentación de la API | OpenAPI · Swagger UI |
| Desarrollo | uv · Node.js · npm · ESLint |
| Diseño y colaboración | Figma · Git |

## Arquitectura

React presenta el catálogo y el panel interno. Django gestiona el inicio de sesión y los permisos. La API en Render puede conectarse a PostgreSQL y al bucket de fotografías de Supabase.

```mermaid
flowchart LR
    React --> API[Django y DRF en Render]
    API --> DB[PostgreSQL]
    API --> Storage[Supabase Storage]
```

## Ejecución local

Se requiere **uv** y **Node.js 22.12 o superior** con npm. Los comandos están preparados para **Windows con PowerShell**, comenzando desde la raíz del repositorio.

### Docker Compose

Desde la raíz, configurá `POSTGRES_PASSWORD` y `DJANGO_SECRET_KEY` en `.env` a partir de `.env.example` y ejecutá:

    docker compose up --build -d

El frontend abre en <http://localhost:5173/>. Nginx sirve la compilación de Vite y reenvía las solicitudes a `/api/` al servicio Django. El backend también está disponible en <http://127.0.0.1:8000/> y Swagger en <http://localhost:5173/api/docs/>.

### 1. Iniciar el backend

Preparar el entorno e instalar la dependencia actual del backend la primera vez.

```powershell
cd backend
uv venv --python 3.14
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
python manage.py migrate
```

Iniciar el servidor de Django.

```powershell
python manage.py runserver
```

Disponible en **http://127.0.0.1:8000/**.

Estos pasos usan SQLite para desarrollo sin Docker. Docker Compose usa su propio PostgreSQL local.

### 2. Iniciar el frontend

Abrir una segunda terminal desde la raíz del repositorio e instalar las dependencias.

```powershell
cd frontend
npm ci
```

Iniciar el servidor de Vite.

```powershell
npm run dev
```

Abrir la URL indicada en la terminal, normalmente **http://localhost:5173/**.

<details>
<summary><strong>Comandos de verificación</strong></summary>

Desde `backend`, revisar la configuración de Django.

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py check
```

Desde `frontend`, ejecutar el linter y comprobar la compilación.

```powershell
npm run lint
npm run build
```

</details>

## Migración de producción a Supabase

1. Creá un proyecto de Supabase para Mary Detalles. Desactivá la **Data API** antes de importar las tablas del CRM. Django se conecta directamente a PostgreSQL y aplica los permisos de la aplicación.
2. En **Connect**, copiá la URL del **Session pooler** (puerto 5432). Creá el bucket privado `mary-detalles-media` y habilitá el acceso S3 en **Storage → Configuration**.
3. Exportá la base que contiene los datos vigentes. Si esos datos están en Render, respaldá desde su URL externa antes de cambiar el despliegue. Si están en Docker, exportá el servicio `db`. Durante la copia final pausá las escrituras para que no se pierdan registros nuevos.

Desde PowerShell, con Docker disponible, este ejemplo copia PostgreSQL de Render a un proyecto Supabase con el esquema `public` vacío. Elegí en Supabase una versión de PostgreSQL igual o superior a la del origen y usá la imagen de la versión de destino. El ejemplo usa PostgreSQL 17.

```powershell
$pgImage = 'postgres:17-alpine'
$backupDir = (New-Item -ItemType Directory -Path (Join-Path $env:TEMP "mary-detalles-$(Get-Date -Format yyyyMMdd-HHmmss)")).FullName
$env:SOURCE_DB_URL = [System.Net.NetworkCredential]::new('', (Read-Host 'External Database URL de Render' -AsSecureString)).Password
$env:TARGET_DB_URL = [System.Net.NetworkCredential]::new('', (Read-Host 'URL del Session pooler de Supabase' -AsSecureString)).Password

try {
    docker run --rm -e SOURCE_DB_URL -e PGSSLMODE=require `
        --mount "type=bind,source=$backupDir,target=/backup" $pgImage `
        sh -ec 'pg_dump --dbname="$SOURCE_DB_URL" --schema=public --format=custom -f /backup/marydetalles.dump'
    if ($LASTEXITCODE -ne 0) { throw 'Falló el respaldo de origen.' }

    docker run --rm -e TARGET_DB_URL -e PGSSLMODE=require `
        --mount "type=bind,source=$backupDir,target=/backup" $pgImage `
        sh -ec 'pg_restore --list /backup/marydetalles.dump > /backup/full.list; sed -E "/^[0-9]+; [0-9]+ [0-9]+ (SCHEMA - public|COMMENT - SCHEMA public)( |$)/s/^/;/" /backup/full.list > /backup/restore.list; pg_restore --dbname="$TARGET_DB_URL" --use-list=/backup/restore.list --no-owner --no-privileges --single-transaction /backup/marydetalles.dump'
    if ($LASTEXITCODE -ne 0) { throw 'Falló la restauración en Supabase.' }
} finally {
    Remove-Item Env:SOURCE_DB_URL, Env:TARGET_DB_URL -ErrorAction SilentlyContinue
}
```

Si el origen es Docker, reemplazá el comando de respaldo de Render por estos dos comandos para guardar el mismo `marydetalles.dump`. Usá el mismo procedimiento de restauración.

```powershell
docker compose exec -T db pg_dump -U marydetalles -d marydetalles -n public -Fc -f /tmp/marydetalles.dump
docker compose cp db:/tmp/marydetalles.dump "$backupDir/marydetalles.dump"
```

Las fotos se copian por separado. Copiá el directorio con `docker compose cp backend:/app/media/catalogo "$backupDir/catalogo"` y subí sus archivos al prefijo `catalogo/` del bucket privado. Conservá los nombres y las extensiones para que las URLs existentes de Django puedan abrir las fotos. Si también subiste fotos desde Render, recuperá esos archivos mientras el servicio todavía los tenga.

En **Environment** del servicio `mary-detalles-api` configurá estas variables después de importar y verificar los datos y las fotos:

| Variable | Valor |
| --- | --- |
| `SUPABASE_DATABASE_URL` | URL del Session pooler de Supabase con la contraseña de la base |
| `SUPABASE_STORAGE_BUCKET` | `mary-detalles-media` |
| `SUPABASE_STORAGE_ENDPOINT` | Endpoint HTTPS de S3 indicado en Supabase |
| `SUPABASE_STORAGE_REGION` | Región indicada en la configuración S3 |
| `SUPABASE_STORAGE_ACCESS_KEY_ID` | Access Key ID generado en Supabase |
| `SUPABASE_STORAGE_SECRET_ACCESS_KEY` | Secret Access Key generado en Supabase |

Publicá la versión con esta configuración y verificá login, conteos de leads/productos/promociones, lectura de una foto migrada y subida de una foto nueva. Render aplica las migraciones de Django al iniciar. La configuración de Render conserva la conexión anterior en `DATABASE_URL`. Podés revertir el cambio quitando `SUPABASE_DATABASE_URL` y las cinco variables de Storage mientras la base original siga disponible. Los registros escritos en Supabase después del cambio requieren una copia aparte antes de revertir.

## Documentación

El README reunirá la presentación del proyecto, el equipo, la arquitectura, las instrucciones de ejecución y las convenciones de trabajo.

El contrato OpenAPI de la API se puede consultar y probar en [Swagger UI de Mary Detalles](https://mary-detalles-api.onrender.com/api/docs/).

Los diseños y flujos de navegación se mantendrán en Figma. Las tareas, responsables y avances se registrarán en el tablero del backlog.

## Diseño y planificación

| Recurso | Enlace |
| --- | --- |
| Prototipo en Figma | [Ver prototipo](https://www.figma.com/design/q2HiEVQQKl0NNbUBaJDJTM/MARY-DETALLES-%E2%80%93-GU%C3%8DA-DE-ESTILO.?node-id=58-2&p=f&t=1YMaKpECiCSphoeb-0) |
| Tablero del backlog | [Ver Tablero](https://github.com/users/ferjovel06/projects/2/views/1) |

## Convenciones de trabajo

| Aspecto | Convención |
| --- | --- |
| Ramas principales | Usar `dev` para integrar el trabajo en desarrollo y `prod` para las versiones estables listas para producción. |
| Ramas por tarea | Crear las ramas desde `dev`, con nombres como `feat/catalogo`, `fix/cotizacion` o `docs/readme`, e integrar los cambios de vuelta en `dev`. |
| Commits | Usar mensajes breves y descriptivos, como `feat: agregar filtros al catálogo`. |
| Revisión | Solicitar la revisión de otro integrante antes de integrar cambios a `dev`. |
| Entregas | Integrar `dev` en `prod` cuando los cambios estén revisados y verificados. |
| Backlog | Asociar los cambios con una tarjeta y mantener actualizado su estado. |
| Código | Usar `snake_case` en Python, `camelCase` en JavaScript y `PascalCase` para componentes de React. |
| Verificación | Ejecutar los comandos de verificación correspondientes antes de solicitar revisión. |
| Documentación | Actualizar el README cuando cambien la instalación, la arquitectura o los recursos. Mantener el esquema OpenAPI actualizado al modificar endpoints, validaciones o permisos. |
