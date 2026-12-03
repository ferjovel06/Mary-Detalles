import re
import zlib
from pathlib import PurePath
from uuid import uuid4

from django.core.files.storage import default_storage
from django.http import FileResponse, Http404
from django.views.decorators.http import require_safe
from rest_framework import serializers


PHOTO_URL_PREFIX = "/api/comercio/fotos/"
PHOTO_FILENAME = re.compile(r"[a-f0-9]{32}\.(?:jpg|png|webp)")
MAX_PHOTO_SIZE = 5 * 1024 * 1024
CONTENT_TYPES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


def is_catalog_photo_url(url):
    return url.startswith(PHOTO_URL_PREFIX) and url.endswith("/") and bool(
        PHOTO_FILENAME.fullmatch(url[len(PHOTO_URL_PREFIX):-1])
    )


def is_png(data):
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    offset = 8
    saw_data = False
    while offset + 12 <= len(data):
        size = int.from_bytes(data[offset:offset + 4], "big")
        end = offset + 8 + size
        if end + 4 > len(data):
            return False
        kind = data[offset + 4:offset + 8]
        if offset == 8:
            if kind != b"IHDR" or size != 13:
                return False
            header = data[offset + 8:end]
            if not all(int.from_bytes(header[i:i + 4], "big") for i in (0, 4)):
                return False
        if zlib.crc32(data[offset + 4:end]) != int.from_bytes(data[end:end + 4], "big"):
            return False
        offset = end + 4
        if kind == b"IDAT":
            saw_data = saw_data or size > 0
        if kind == b"IEND":
            return saw_data and size == 0 and offset == len(data)
    return False


def is_jpeg(data):
    if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
        return False
    offset = 2
    saw_dimensions = False
    while offset + 4 < len(data) and data[offset] == 0xFF:
        while offset < len(data) and data[offset] == 0xFF:
            offset += 1
        if offset + 2 >= len(data):
            return False
        marker = data[offset]
        size = int.from_bytes(data[offset + 1:offset + 3], "big")
        end = offset + 1 + size
        if size < 2 or end > len(data) - 2:
            return False
        if marker in (0xC0, 0xC1, 0xC2, 0xC3) and size >= 8:
            saw_dimensions = all(
                int.from_bytes(data[offset + i:offset + i + 2], "big") for i in (4, 6)
            )
        if marker == 0xDA:
            return saw_dimensions and size >= 6 and end < len(data) - 2
        offset = end
    return False


def is_webp(data):
    if (
        len(data) < 26 or data[:4] != b"RIFF" or data[8:12] != b"WEBP"
        or int.from_bytes(data[4:8], "little") != len(data) - 8
    ):
        return False
    offset = 12
    saw_image = False
    while offset + 8 <= len(data):
        size = int.from_bytes(data[offset + 4:offset + 8], "little")
        start = offset + 8
        end = start + size
        if end + size % 2 > len(data):
            return False
        kind = data[offset:offset + 4]
        if kind == b"VP8 " and size >= 10:
            saw_image = data[start + 3:start + 6] == b"\x9d\x01\x2a"
        if kind == b"VP8L" and size >= 5:
            saw_image = data[start] == 0x2F
        offset = end + size % 2
    return saw_image and offset == len(data)


IMAGE_CHECKS = {"jpg": is_jpeg, "png": is_png, "webp": is_webp}


def validate_uploaded_photo(upload):
    extension = PurePath(upload.name).suffix.lower().lstrip(".")
    if extension == "jpeg":
        extension = "jpg"
    check = IMAGE_CHECKS.get(extension)
    if check is None:
        raise serializers.ValidationError("Seleccioná una imagen JPG, PNG o WebP.")
    if upload.size > MAX_PHOTO_SIZE:
        raise serializers.ValidationError("La imagen no puede superar los 5 MiB.")
    data = upload.read(MAX_PHOTO_SIZE + 1)
    if len(data) > MAX_PHOTO_SIZE or not check(data):
        raise serializers.ValidationError("El archivo no es una imagen válida del formato seleccionado.")
    upload.seek(0)
    return extension


def store_catalog_photo(upload, extension):
    return default_storage.save(f"catalogo/{uuid4().hex}.{extension}", upload)


@require_safe
def catalog_photo(request, filename):
    if not PHOTO_FILENAME.fullmatch(filename):
        raise Http404
    try:
        handle = default_storage.open(f"catalogo/{filename}", "rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    extension = filename.rsplit(".", 1)[1]
    response = FileResponse(handle, content_type=CONTENT_TYPES[extension], filename=filename)
    response["X-Content-Type-Options"] = "nosniff"
    return response
