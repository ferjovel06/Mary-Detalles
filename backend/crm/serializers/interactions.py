from rest_framework import serializers

from crm.models.interactions import Interaccion


class InteraccionSerializer(serializers.ModelSerializer):
    registrada_por = serializers.SlugRelatedField(
        slug_field="username", read_only=True, allow_null=True,
    )

    def validate_tipo(self, value):
        if value == Interaccion.Tipo.CAMBIO_ESTADO:
            raise serializers.ValidationError("Los cambios de estado se registran automáticamente.")
        return value

    class Meta:
        model = Interaccion
        fields = ("id", "lead", "tipo", "nota", "fecha", "registrada_por")
        read_only_fields = ("id", "lead")
