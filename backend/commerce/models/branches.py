from django.conf import settings
from django.db import models

from commerce.validators.catalog import validate_photo_url


class Sucursal(models.Model):
    slug = models.SlugField(max_length=120, unique=True)
    nombre = models.CharField(max_length=120)
    direccion = models.CharField(max_length=255, blank=True)
    horario = models.CharField(max_length=200, blank=True)
    telefono = models.CharField(max_length=25, blank=True)
    mapa_url = models.URLField(max_length=500, blank=True)
    foto_url = models.CharField(max_length=500, blank=True, validators=[validate_photo_url])
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ("nombre", "pk")
        verbose_name_plural = "sucursales"

    def __str__(self):
        return self.nombre


class HorarioSucursal(models.Model):
    class Dia(models.IntegerChoices):
        LUNES = 0, "Lunes"
        MARTES = 1, "Martes"
        MIERCOLES = 2, "Miércoles"
        JUEVES = 3, "Jueves"
        VIERNES = 4, "Viernes"
        SABADO = 5, "Sábado"
        DOMINGO = 6, "Domingo"

    sucursal = models.ForeignKey(Sucursal, on_delete=models.CASCADE, related_name="horarios")
    dia = models.PositiveSmallIntegerField(choices=Dia.choices)
    apertura = models.TimeField()
    cierre = models.TimeField()

    class Meta:
        ordering = ("dia",)
        verbose_name_plural = "horarios de sucursal"
        constraints = [
            models.UniqueConstraint(fields=("sucursal", "dia"), name="commerce_horario_un_dia"),
            models.CheckConstraint(condition=models.Q(dia__lte=6), name="commerce_horario_dia_valido"),
            models.CheckConstraint(
                condition=models.Q(apertura__lt=models.F("cierre")), name="commerce_horario_orden",
            ),
        ]

    def __str__(self):
        return f"{self.sucursal} · {self.get_dia_display()}"


class PerfilSucursal(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil_sucursal",
    )
    sucursal = models.ForeignKey(Sucursal, on_delete=models.PROTECT, related_name="perfiles")

    class Meta:
        verbose_name = "perfil de sucursal"
        verbose_name_plural = "perfiles de sucursal"

    def __str__(self):
        return f"{self.user} ({self.sucursal})"
