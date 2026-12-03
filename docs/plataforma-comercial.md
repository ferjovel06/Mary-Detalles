# Plataforma comercial de Mary Detalles

El sitio público permite explorar los productos de Chinandega y Masaya y enviar una solicitud de cotización. El área de gestión usa las cuentas y el JWT de Django. Las cotizaciones conservan los datos de la ERS en una tabla propia y el CRM mantiene su contrato de leads.

El vendedor accede en el CRM a sus leads asignados y las altas que realiza se asignan a su cuenta. La bandeja de cotizaciones se restringe por la sucursal asignada. Los administradores gestionan ambas áreas.

## Arranque local

1. Desde la raíz, prepará un entorno Python con las dependencias de `backend/requirements.txt`, ejecutá `python backend/manage.py migrate` y creá un administrador con `python backend/manage.py createsuperuser`.
2. En PowerShell, ejecutá `$env:DJANGO_DEBUG = "1"` y luego `python backend/manage.py runserver`. En Django Admin, cargá las sedes y sus datos oficiales. Usá los slugs `chinandega` y `masaya` y guardá el teléfono con código internacional para WhatsApp. La URL del mapa es opcional.
3. Desde `frontend`, ejecutá `npm ci` y `npm run dev`. El proxy de Vite reenvía las solicitudes de la API a Django.
4. El inicio público permite navegar el catálogo. Desde `/#/gestion` podés iniciar sesión, crear cuentas de vendedor para las sedes cargadas y registrar productos.
5. En **Gestión → Categorías**, creá una categoría activa antes de registrar productos en una instalación nueva. La migración genera las categorías de los productos existentes. Desactivar una categoría oculta sus productos en el catálogo hasta reactivarla o reasignarlos.

El CRM usa la API real por defecto. Entrá por `/#/leads` para gestionar leads e interacciones, por `/#/kanban` para avanzar los estados y por `/#/metricas` con una cuenta de administrador. Para ejecutar la demostración con datos ficticios, usá `npm run dev:demo`.

El cliente se registra en `/#/tienda/registro` e ingresa por `/#/tienda/ingresar`. Desde **Mi cuenta** puede editar su nombre y teléfono y consultar el estado de las cotizaciones que haya enviado con sesión iniciada. Las solicitudes anónimas siguen disponibles y se mantienen sin cuenta asociada.

Las direcciones, teléfonos, horarios, fotografías y precios se ingresan con los datos del negocio. Para probar el flujo sin depender de ellos, las pruebas automatizadas crean sus propios registros ficticios.

Si cargás una URL HTTPS de inserción de Google Maps o de OpenStreetMap, se muestra el mapa en la ficha de la sucursal. Los enlaces habituales se abren aparte. La dirección y los datos de contacto se muestran en ambos casos.

## Contrato

Las rutas de la tabla tienen el prefijo `/api/comercio/`. La autenticación se realiza con `POST /api/auth/token/`. En gestión se envía `Authorization: Bearer <access>`.

| Método | Ruta | Resultado y permisos |
|---|---|---|
| GET | `sucursales/` | Sucursales activas con dirección, horario, teléfono y enlace de mapa. |
| GET | `categorias/` | Categorías activas para la tienda y el formulario de productos. |
| GET | `productos/`, `productos/{id}/` | Catálogo público de productos activos. El listado admite `q`, `categoria`, `ocasion`, `sucursal` y `destacado`. |
| POST | `cotizaciones/` | Requiere `nombre`, `telefono`, `sucursal`, `producto` y `detalles`. Devuelve `201` con el identificador y estado inicial. |
| GET, POST | `gestion/productos/` | Consulta y alta de productos. El vendedor trabaja con la sede que tiene asignada. |
| GET, PATCH | `gestion/productos/{id}/` | Consulta, edición y baja lógica. El vendedor propone el cambio de precio para aprobación. |
| GET, POST, PATCH, DELETE | `gestion/categorias/` y `gestion/categorias/{id}/` | Administración de categorías. Las que ya tienen productos se pueden desactivar. |
| POST | `gestion/productos/{id}/fotos/` | Adjunta un archivo PNG, JPEG o WebP mediante el campo multipart `foto`, con un máximo de 5 MiB. |
| GET | `fotos/{nombre}/` | Devuelve una imagen del catálogo bajo su nombre generado por el servidor. |
| GET | `gestion/cotizaciones/?sucursal={id}` | Solicitudes disponibles para el rol y la sede del usuario. El filtro por sede es opcional. |
| GET, PATCH | `gestion/cotizaciones/{id}/` | Consulta y actualización de estado entre pendiente, en atención y finalizada. |
| GET, POST | `gestion/cotizaciones/{id}/observaciones/` | Historial y registro de notas. El servidor asigna el autor. |
| GET, POST | `gestion/cuentas/` | Consulta y alta de cuentas internas por un administrador. |
| GET, PATCH | `gestion/cuentas/{id}/` | Consulta, edición y desactivación de cuentas por un administrador. |
| GET | `gestion/precios/` | Propuestas de precio para revisión administrativa. |
| POST | `gestion/precios/{id}/resolver/` | Aprueba o rechaza. Una aprobación actualiza el precio publicado. |
| GET | `gestion/historial/` | Historial administrativo de cambios del catálogo. |
| POST | `clientes/registro/`, `clientes/sesion/` | Alta e inicio de sesión. El token de cliente se limita a las funciones públicas autenticadas. |
| GET, PATCH | `clientes/perfil/` | Consulta y edición del perfil del cliente autenticado. |
| GET | `clientes/cotizaciones/` | Cotizaciones pertenecientes al cliente autenticado. |

El servidor usa `400` para entradas inválidas, `401` para JWT ausente o inválido, `403` para roles sin permiso y `404` para registros inexistentes o fuera de la sucursal del vendedor.

Los archivos de fotos se guardan en `backend/media` por defecto. Con Compose se conservan en el volumen `catalog_media`.

## Verificación

Ejecutá `python backend/manage.py makemigrations --check --dry-run` y `python backend/manage.py test crm commerce`. Desde `frontend`, ejecutá `npm run lint` y `npm run build`.

| Historias de Semana 3 | Evidencia revisada |
|---|---|
| HU-01 a HU-04, HU-06, HU-07 y HU-10 | Catálogo de productos activos y sedes visibles, búsqueda por nombre o descripción, filtros, ficha, fotos, enlaces de sucursal y estado sin destacados. |
| HU-05, HU-09, HU-17 y HU-18 | Alta pública validada, consulta filtrada por sucursal, cambio de estado y notas con autor y fecha. |
| HU-08, HU-15 y HU-16 | Gestión interna, baja lógica, validación de archivo y propuesta de precio con conservación del valor publicado. |
| HU-11, HU-12, HU-14, HU-19 y HU-20 | JWT, permisos y asignación por sede, gestión administrativa y revocación de acceso para cuentas desactivadas. |
| HU-13 y HU-21 | Historial de cambios, aprobación y rechazo con registro de autor y control de propuestas desactualizadas. |

La auditoría compara la implementación con la ERS v2, el backlog y los criterios de Semana 3. El recorrido visual completo en navegador, PostgreSQL con el motor de Docker, y los objetivos de rendimiento, compatibilidad y disponibilidad de la ERS requieren verificación adicional en un entorno activo. Figma devolvió los mockups de escritorio, pero restringió la descarga de los recursos gráficos originales.
