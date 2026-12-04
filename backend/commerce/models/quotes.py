from django.conf import settings
from django.db import models


class SolicitudCotizacion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_ATENCION = "en_atencion", "En atención"
        FINALIZADA = "finalizada", "Finalizada"

    nombre = models.CharField(max_length=120)
    telefono = models.CharField(max_length=25)
    sucursal = models.ForeignKey(
        "commerce.Sucursal", on_delete=models.PROTECT, related_name="cotizaciones",
    )
    producto = models.ForeignKey(
        "commerce.Producto", on_delete=models.PROTECT, related_name="cotizaciones",
    )
    cliente = models.ForeignKey(
        "commerce.PerfilCliente", null=True, blank=True, on_delete=models.SET_NULL, related_name="cotizaciones",
    )
    detalles = models.TextField(blank=True, max_length=2000)
    estado = models.CharField(
        max_length=12, choices=Estado.choices, default=Estado.PENDIENTE,
    )
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-creada_en", "-pk")

    def __str__(self):
        return f"Cotización {self.pk}"


class ObservacionSolicitud(models.Model):
    solicitud = models.ForeignKey(
        SolicitudCotizacion, on_delete=models.CASCADE, related_name="observaciones",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name="observaciones_cotizaciones",
    )
    fecha = models.DateTimeField(auto_now_add=True)
    nota = models.TextField(max_length=2000)

    class Meta:
        ordering = ("-fecha", "-pk")
