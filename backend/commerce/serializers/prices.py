from rest_framework import serializers

from commerce.models.prices import CambioCatalogo, SolicitudPrecio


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
