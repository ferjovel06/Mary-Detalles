from django.db import models
from django.db.models import F, Q


class Promocion(models.Model):
    titulo = models.CharField(max_length=120, unique=True)
    descripcion = models.TextField()
    inicio = models.DateField()
    fin = models.DateField()
    demostrativa = models.BooleanField(default=False)

    class Meta:
        ordering = ("pk",)
        verbose_name = "promoción"
        verbose_name_plural = "promociones"
        constraints = [
            models.CheckConstraint(condition=Q(fin__gte=F("inicio")), name="commerce_promocion_fechas_ordenadas"),
        ]

    def __str__(self):
        return self.titulo
