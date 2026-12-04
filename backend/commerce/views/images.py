from django.core.files.storage import default_storage
from django.http import FileResponse, Http404
from django.views.decorators.http import require_safe

from commerce.services.images import CONTENT_TYPES, PHOTO_FILENAME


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
