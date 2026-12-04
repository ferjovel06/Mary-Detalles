from django.conf import settings
from django.db import models


class CambioCatalogo(models.Model):
    PRECIO_PUBLICADO = "precio_publicado"

    producto = models.ForeignKey("commerce.Producto", on_delete=models.PROTECT)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    accion = models.CharField(max_length=40)
    detalles = models.JSONField(default=dict, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-creado_en", "-pk")
        indexes = [models.Index(fields=("producto", "accion", "id"))]
        verbose_name = "cambio de catálogo"
        verbose_name_plural = "cambios de catálogo"


class SolicitudPrecio(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"

    producto = models.ForeignKey("commerce.Producto", on_delete=models.PROTECT)
    precio_anterior = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    precio_propuesto = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    ultima_publicacion = models.ForeignKey(
        CambioCatalogo, null=True, on_delete=models.PROTECT, related_name="+",
    )
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)
    solicitado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="precios_solicitados",
    )
    resuelto_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="precios_resueltos",
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    resuelto_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-creado_en", "-pk")
        verbose_name = "solicitud de precio"
        verbose_name_plural = "solicitudes de precio"
