from django.conf import settings
from django.db import models, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers, status
from rest_framework.exceptions import APIException
from rest_framework.response import Response

from .access import IsCommerceAdmin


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


class SolicitudPrecioSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="producto.nombre", read_only=True)
    solicitado_por = serializers.CharField(source="solicitado_por.username", read_only=True, allow_null=True)
    resuelto_por = serializers.CharField(source="resuelto_por.username", read_only=True, allow_null=True)

    class Meta:
        model = SolicitudPrecio
        fields = (
            "id", "producto", "producto_nombre", "precio_anterior", "precio_propuesto", "estado",
            "solicitado_por", "resuelto_por", "creado_en", "resuelto_en",
        )


class CambioCatalogoSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="producto.nombre", read_only=True)
    usuario = serializers.CharField(source="usuario.username", read_only=True, allow_null=True)

    class Meta:
        model = CambioCatalogo
        fields = ("id", "producto", "producto_nombre", "usuario", "accion", "detalles", "creado_en")


class FiltroSolicitudesPrecioSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=SolicitudPrecio.Estado.choices, required=False)


class ResolverSolicitudPrecioSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=("aprobar", "rechazar"))


class ConflictoSolicitudPrecio(APIException):
    status_code = status.HTTP_409_CONFLICT


class SolicitudesPrecioView(generics.ListAPIView):
    permission_classes = (IsCommerceAdmin,)
    serializer_class = SolicitudPrecioSerializer
    queryset = SolicitudPrecio.objects.select_related("producto", "solicitado_por", "resuelto_por")

    def get_queryset(self):
        filters = FiltroSolicitudesPrecioSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return super().get_queryset().filter(**filters.validated_data)


class ResolverSolicitudPrecioView(generics.GenericAPIView):
    permission_classes = (IsCommerceAdmin,)
    serializer_class = ResolverSolicitudPrecioSerializer

    @transaction.atomic
    def post(self, request, pk):
        from .catalog import Producto

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        aprobar = serializer.validated_data["decision"] == "aprobar"

        referencia = get_object_or_404(SolicitudPrecio.objects.only("producto_id"), pk=pk)
        producto = get_object_or_404(Producto.objects.select_for_update(), pk=referencia.producto_id)
        solicitud = get_object_or_404(SolicitudPrecio.objects.select_for_update(), pk=pk)
        if solicitud.estado != SolicitudPrecio.Estado.PENDIENTE:
            raise ConflictoSolicitudPrecio("Esta solicitud ya fue resuelta.")

        if aprobar:
            if (
                producto.precio_orientativo != solicitud.precio_anterior
                or latest_price_publication_id(producto) != solicitud.ultima_publicacion_id
            ):
                raise ConflictoSolicitudPrecio("El precio publicado cambió desde que se solicitó este precio.")

            producto.precio_orientativo = solicitud.precio_propuesto
            producto.save(update_fields=("precio_orientativo", "actualizado_en"))
            record_catalog_change(producto, request.user, CambioCatalogo.PRECIO_PUBLICADO, {
                "solicitud": solicitud.pk,
                "precio_anterior": str(solicitud.precio_anterior) if solicitud.precio_anterior is not None else None,
                "precio_nuevo": str(solicitud.precio_propuesto) if solicitud.precio_propuesto is not None else None,
            })

        solicitud.estado = SolicitudPrecio.Estado.APROBADA if aprobar else SolicitudPrecio.Estado.RECHAZADA
        solicitud.resuelto_por = request.user
        solicitud.resuelto_en = timezone.now()
        solicitud.save(update_fields=("estado", "resuelto_por", "resuelto_en"))
        return Response(SolicitudPrecioSerializer(solicitud).data)


class HistorialCatalogoView(generics.ListAPIView):
    permission_classes = (IsCommerceAdmin,)
    serializer_class = CambioCatalogoSerializer
    queryset = CambioCatalogo.objects.select_related("producto", "usuario")
