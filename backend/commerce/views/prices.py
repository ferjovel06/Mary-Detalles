from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import APIException
from rest_framework.response import Response

from commerce.models.prices import CambioCatalogo, SolicitudPrecio
from commerce.permissions import IsCommerceAdmin
from commerce.serializers.prices import (
    CambioCatalogoSerializer,
    FiltroSolicitudesPrecioSerializer,
    ResolverSolicitudPrecioSerializer,
    SolicitudPrecioSerializer,
)
from commerce.services.prices import latest_price_publication_id, record_catalog_change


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
        from commerce.models.catalog import Producto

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
