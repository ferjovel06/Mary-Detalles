# Organización del backend

Las aplicaciones `crm` y `commerce` agrupan sus archivos por responsabilidad. Dentro de cada carpeta, los módulos conservan el nombre de la funcionalidad: `branches`, `catalog`, `customers`, `leads`, etc.

| Ubicación | Responsabilidad |
|---|---|
| `models/` | Modelos de Django y relaciones. `__init__.py` exporta los modelos para que Django los descubra. |
| `serializers/` | Validación y representación de los datos de la API. |
| `views/` | Vistas, endpoints y gestión de solicitudes HTTP. |
| `services/` | Funciones de apoyo para precios, cuentas, sesiones, métricas y archivos. |
| `validators/` | Validadores reutilizables de comercio. |
| `authentication.py` | Autenticación mediante JWT. |
| `permissions.py` | Permisos por rol y alcance de los datos. |
| `urls.py` | Rutas de cada aplicación. `marydetalles/urls.py` las incorpora. |
| `tests/` | Pruebas por funcionalidad, en archivos `test_*.py`. |
| `migrations/` | Historial de cambios de la base de datos. |

Por ejemplo, `Sucursal` y `PerfilSucursal` se definen en `commerce/models/branches.py`; sus serializadores están en `commerce/serializers/branches.py` y sus vistas en `commerce/views/branches.py`.

`commerce/catalog.py` conserva únicamente la importación del validador de fotos que utiliza la migración inicial. Su implementación está en `commerce/validators/catalog.py`. Este enlace permite mantener intactas las migraciones existentes.

## Cargar los datos de ejemplo de Figma

Desde la raíz del repositorio, para actualizar y poblar la base de Docker:

```powershell
docker compose up -d --build
docker compose exec backend python manage.py migrate --noinput
docker compose exec backend python manage.py cargar_demo_figma
```

Para SQLite local, con el entorno del backend activado:

```powershell
python backend/manage.py migrate
python backend/manage.py cargar_demo_figma
```

La carga agrega sucursales, categorías, productos y promociones demostrativas. Completa campos vacíos con datos ficticios identificados y actualiza las imágenes de ejemplo de la carga anterior cuando hay versiones de mayor resolución. Conserva las fotos subidas por el usuario y los datos de contacto que ya estaban registrados.

## Verificación

Desde la raíz del repositorio, con el entorno del backend activado:

```powershell
python backend/manage.py check
python backend/manage.py makemigrations --check --dry-run
python backend/manage.py test crm commerce
```

Para ejecutar una aplicación o un módulo:

```powershell
python backend/manage.py test crm.tests
python backend/manage.py test commerce.tests.test_catalog
```
