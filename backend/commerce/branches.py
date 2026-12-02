from django.conf import settings
from django.db import models
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny


class Sucursal(models.Model):
    slug = models.SlugField(max_length=120, unique=True)
    nombre = models.CharField(max_length=120)
    direccion = models.CharField(max_length=255)
    horario = models.CharField(max_length=200)
    telefono = models.CharField(max_length=25)
    mapa_url = models.URLField(max_length=500, blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ("nombre", "pk")
        verbose_name_plural = "sucursales"

    def __str__(self):
        return self.nombre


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


class SucursalPublicaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sucursal
        fields = ("id", "slug", "nombre", "direccion", "horario", "telefono", "mapa_url")


class SucursalesPublicasView(generics.ListAPIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)
    queryset = Sucursal.objects.filter(activa=True)
    serializer_class = SucursalPublicaSerializer
