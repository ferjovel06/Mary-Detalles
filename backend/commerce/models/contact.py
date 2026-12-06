from django.db import models


class MensajeContacto(models.Model):
    nombre = models.CharField(max_length=120)
    correo = models.EmailField()
    mensaje = models.TextField(max_length=2000)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-creado_en", "-pk")
        verbose_name = "mensaje de contacto"
        verbose_name_plural = "mensajes de contacto"

    def __str__(self):
        return self.nombre
