from django.db import models
from django.db.models.functions import Lower


class Categoria(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(max_length=500, blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ("nombre", "pk")
        verbose_name = "categoría"
        verbose_name_plural = "categorías"
        constraints = [models.UniqueConstraint(Lower("nombre"), name="commerce_categoria_nombre_unico")]

    def __str__(self):
        return self.nombre
