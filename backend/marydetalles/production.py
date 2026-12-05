import os
from urllib.parse import urlsplit

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

from .settings import *  # noqa: F403


def https_origin(name):
    value = os.environ[name]
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https" or not parsed.hostname
        or parsed.username or parsed.password or parsed.path
        or parsed.query or parsed.fragment
    ):
        raise ImproperlyConfigured(f"{name} debe ser un origen HTTPS sin ruta.")
    return value


DEBUG = False
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
if not SECRET_KEY:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY es obligatorio en producción.")

ALLOWED_HOSTS = [os.environ["RENDER_EXTERNAL_HOSTNAME"]]
CORS_ALLOWED_ORIGINS = [https_origin("FRONTEND_ORIGIN")]
CORS_URLS_REGEX = r"^/api/.*$"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

supabase_database_url = os.getenv("SUPABASE_DATABASE_URL")
database_url = supabase_database_url or os.environ["DATABASE_URL"]
DATABASES = {
    "default": dj_database_url.parse(
        database_url, conn_max_age=60, conn_health_checks=True,
    ),
}
if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
    raise ImproperlyConfigured("La base de producción debe usar PostgreSQL.")

if supabase_database_url:
    options = DATABASES["default"].setdefault("OPTIONS", {})
    if options.get("sslmode") not in {"require", "verify-ca", "verify-full"}:
        options["sslmode"] = "require"

storage_options = {
    "bucket_name": os.getenv("SUPABASE_STORAGE_BUCKET"),
    "endpoint_url": os.getenv("SUPABASE_STORAGE_ENDPOINT"),
    "region_name": os.getenv("SUPABASE_STORAGE_REGION"),
    "access_key": os.getenv("SUPABASE_STORAGE_ACCESS_KEY_ID"),
    "secret_key": os.getenv("SUPABASE_STORAGE_SECRET_ACCESS_KEY"),
}
if any(storage_options.values()):
    if not all(storage_options.values()):
        raise ImproperlyConfigured("Completá las cinco variables SUPABASE_STORAGE_*.")
    if urlsplit(storage_options["endpoint_url"]).scheme != "https":
        raise ImproperlyConfigured("SUPABASE_STORAGE_ENDPOINT debe usar HTTPS.")

    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                **storage_options,
                "addressing_style": "path",
                "signature_version": "s3v4",
                "default_acl": None,
            },
        },
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }

INSTALLED_APPS = [*INSTALLED_APPS, "corsheaders"]  # noqa: F405
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    MIDDLEWARE[0],  # noqa: F405
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *MIDDLEWARE[1:],  # noqa: F405
]
STATIC_ROOT = BASE_DIR / "staticfiles"  # noqa: F405
