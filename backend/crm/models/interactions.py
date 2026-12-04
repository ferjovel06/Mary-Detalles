from django.conf import settings
from django.db import models

from crm.models.leads import Lead


class Interaccion(models.Model):
    class Tipo(models.TextChoices):
        LLAMADA = "llamada", "Llamada"
        WHATSAPP = "whatsapp", "WhatsApp"
        CORREO = "correo", "Correo"
        REUNION = "reunion", "Reunión"
        CAMBIO_ESTADO = "cambio_estado", "Cambio de estado"

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="interacciones")
    tipo = models.CharField(max_length=13, choices=Tipo.choices)
    nota = models.TextField(max_length=2000)
    fecha = models.DateTimeField()
    registrada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name="interacciones_registradas",
    )

    class Meta:
        ordering = ("-fecha", "-pk")
        verbose_name = "interacción"
        verbose_name_plural = "interacciones"

    def __str__(self):
        return f"{self.get_tipo_display()} · {self.lead}"
