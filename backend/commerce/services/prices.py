from django.db import transaction

from commerce.models.prices import CambioCatalogo, SolicitudPrecio


def record_catalog_change(product, user, action, details=None):
    return CambioCatalogo.objects.create(
        producto=product, usuario=user, accion=action, detalles=details or {},
    )


def latest_price_publication_id(product):
    return (
        CambioCatalogo.objects.filter(producto=product, accion=CambioCatalogo.PRECIO_PUBLICADO)
        .order_by("-pk")
        .values_list("pk", flat=True)
        .first()
    )


@transaction.atomic
def propose_price(product, requested_price, user):
    product = type(product).objects.select_for_update().get(pk=product.pk)
    return SolicitudPrecio.objects.create(
        producto=product,
        precio_anterior=product.precio_orientativo,
        precio_propuesto=requested_price,
        ultima_publicacion_id=latest_price_publication_id(product),
        solicitado_por=user,
    )
