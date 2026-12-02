# Plataforma comercial de Mary Detalles

El sitio público permite explorar los productos de Chinandega y Masaya y enviar una solicitud de cotización. El área de gestión usa las cuentas y el JWT de Django. Las cotizaciones conservan los datos de la ERS en una tabla propia y el CRM mantiene su contrato de leads.

## Arranque local

1. Desde la raíz, prepará un entorno Python con las dependencias de `backend/requirements.txt`, ejecutá `python backend/manage.py migrate` y creá un administrador con `python backend/manage.py createsuperuser`.
2. Ejecutá `python backend/manage.py runserver`. En Django Admin, cargá las sedes y sus datos oficiales. Usá los slugs `chinandega` y `masaya` y guardá el teléfono con código internacional para WhatsApp. La URL del mapa es opcional.
3. Desde `frontend`, ejecutá `npm ci` y `npm run dev`. El proxy de Vite reenvía las solicitudes de la API a Django.
4. El inicio público permite navegar el catálogo. Desde `/#/gestion` podés iniciar sesión, crear cuentas de vendedor para las sedes cargadas y registrar productos.

Las direcciones, teléfonos, horarios, fotografías y precios se ingresan con los datos del negocio. Para probar el flujo sin depender de ellos, las pruebas automatizadas crean sus propios registros ficticios.

## Contrato

Las rutas de la tabla tienen el prefijo `/api/comercio/`. La autenticación se realiza con `POST /api/auth/token/`. En gestión se envía `Authorization: Bearer <access>`.

| Método | Ruta | Resultado y permisos |
|---|---|---|
| GET | `sucursales/` | Sucursales activas con dirección, horario, teléfono y enlace de mapa. |
| GET | `productos/`, `productos/{id}/` | Catálogo público de productos activos. El listado admite `q`, `categoria`, `ocasion`, `sucursal` y `destacado`. |
| POST | `cotizaciones/` | Recibe `nombre`, `telefono`, `sucursal`, `producto` y `detalles`. Devuelve `201` con el identificador y estado inicial. |
| GET, POST | `gestion/productos/` | Consulta y alta de productos. El vendedor trabaja con la sede que tiene asignada. |
| GET, PATCH | `gestion/productos/{id}/` | Consulta, edición y baja lógica. El vendedor propone el cambio de precio para aprobación. |
| GET | `gestion/cotizaciones/` | Solicitudes disponibles para el rol y la sede del usuario. |
| GET, PATCH | `gestion/cotizaciones/{id}/` | Consulta y actualización de estado entre pendiente, en atención y finalizada. |
| GET, POST | `gestion/cotizaciones/{id}/observaciones/` | Historial y registro de notas. El servidor asigna el autor. |
| GET, POST | `gestion/cuentas/` | Consulta y alta de cuentas internas por un administrador. |
| GET, PATCH | `gestion/cuentas/{id}/` | Consulta, edición y desactivación de cuentas por un administrador. |
| GET | `gestion/precios/` | Propuestas de precio para revisión administrativa. |
| POST | `gestion/precios/{id}/resolver/` | Aprueba o rechaza. Una aprobación actualiza el precio publicado. |
| GET | `gestion/historial/` | Historial administrativo de cambios del catálogo. |

El servidor usa `400` para entradas inválidas, `401` para JWT ausente o inválido, `403` para roles sin permiso y `404` para registros inexistentes o fuera de la sucursal del vendedor.

## Verificación

Ejecutá `python backend/manage.py makemigrations --check --dry-run` y `python backend/manage.py test crm commerce`. Desde `frontend`, ejecutá `npm run lint` y `npm run build`.
