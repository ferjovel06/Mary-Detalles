from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q

from commerce.validators.catalog import validate_photo_urls


class Producto(models.Model):
    sucursal = models.ForeignKey("commerce.Sucursal", on_delete=models.PROTECT, related_name="productos")
    nombre = models.CharField(max_length=180)
    descripcion = models.TextField()
    categoria = models.ForeignKey("commerce.Categoria", on_delete=models.PROTECT, related_name="productos")
    ocasion = models.CharField(max_length=100)
    fotos = models.JSONField(default=list, blank=True, validators=[validate_photo_urls])
    precio_orientativo = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
    )
    personalizacion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)
    destacado = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("nombre", "pk")
        constraints = [
            models.CheckConstraint(
                condition=Q(precio_orientativo__gte=0) | Q(precio_orientativo__isnull=True),
                name="commerce_producto_precio_no_negativo",
            ),
        ]

    def __str__(self):
        return self.nombre
