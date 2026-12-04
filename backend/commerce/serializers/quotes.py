from rest_framework import serializers

from commerce.models.quotes import ObservacionSolicitud, SolicitudCotizacion
from commerce.validators.customers import validate_phone


class PublicQuoteSerializer(serializers.ModelSerializer):
    detalles = serializers.CharField(max_length=2000)

    class Meta:
        model = SolicitudCotizacion
        fields = ("nombre", "telefono", "sucursal", "producto", "detalles")

    def validate_telefono(self, telefono):
        return validate_phone(telefono)

    def validate(self, attrs):
        sucursal = attrs["sucursal"]
        producto = attrs["producto"]
        if not sucursal.activa:
            raise serializers.ValidationError({"sucursal": "La sucursal no está activa."})
        if not producto.activo or not producto.categoria.activa or producto.sucursal_id != sucursal.pk:
            raise serializers.ValidationError({
                "producto": "El producto no está disponible en la sucursal seleccionada.",
            })
        return attrs


class QuoteSerializer(serializers.ModelSerializer):
    sucursal_nombre = serializers.CharField(source="sucursal.nombre", read_only=True)
    producto_nombre = serializers.CharField(source="producto.nombre", read_only=True)

    class Meta:
        model = SolicitudCotizacion
        read_only_fields = (
            "id", "nombre", "telefono", "sucursal", "sucursal_nombre", "producto",
            "producto_nombre", "detalles", "creada_en", "actualizada_en",
        )
        fields = (*read_only_fields, "estado")

    def update(self, instance, validated_data):
        if "estado" in validated_data:
            instance.estado = validated_data["estado"]
            instance.save(update_fields=("estado", "actualizada_en"))
        return instance


class QuoteObservationSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.CharField(
        source="usuario.username", read_only=True, default=None,
    )

    class Meta:
        model = ObservacionSolicitud
        fields = ("id", "usuario", "usuario_nombre", "fecha", "nota")
        read_only_fields = ("id", "usuario", "fecha")


class CustomerQuoteSerializer(serializers.ModelSerializer):
    sucursal = serializers.CharField(source="sucursal.nombre", read_only=True)
    producto = serializers.CharField(source="producto.nombre", read_only=True)

    class Meta:
        model = SolicitudCotizacion
        fields = ("id", "sucursal", "producto", "detalles", "estado", "creada_en")


class QuoteListFilters(serializers.Serializer):
    sucursal = serializers.IntegerField(min_value=1, required=False)
