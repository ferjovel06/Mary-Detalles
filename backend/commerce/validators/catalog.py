from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

from commerce.services.images import is_catalog_photo_url


validate_http_url = URLValidator(schemes=("http", "https"))


def validate_photo_url(url):
    if not is_catalog_photo_url(url):
        validate_http_url(url)


def validate_photo_urls(value):
    if not isinstance(value, list):
        raise ValidationError("Las fotos deben ser una lista de enlaces HTTP o HTTPS.")
    for url in value:
        if not isinstance(url, str):
            raise ValidationError("Cada foto debe ser un enlace HTTP o HTTPS.")
        validate_photo_url(url)
