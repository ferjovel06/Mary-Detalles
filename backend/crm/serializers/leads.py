from collections.abc import Mapping

from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from crm.models.leads import Lead
from crm.permissions import SELLER, active_sellers, get_crm_role


class LeadSerializer(serializers.ModelSerializer):
    asignado_a = serializers.SlugRelatedField(
        slug_field="username", required=False, allow_null=True,
        queryset=active_sellers(),
    )

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request is not None and get_crm_role(request.user) == SELLER:
            assignee = fields["asignado_a"]
            assignee.queryset = assignee.queryset.filter(pk=request.user.pk)
            assignee.allow_null = False
        return fields

    def to_internal_value(self, data):
        request = self.context.get("request")
        if isinstance(data, Mapping) and request is not None and get_crm_role(request.user) == SELLER and "asignado_a" in data:
            if data["asignado_a"] != request.user.username or (
                self.instance is not None and self.instance.asignado_a_id != request.user.pk
            ):
                raise PermissionDenied("No tenés permiso para cambiar la asignación del lead.")
        return super().to_internal_value(data)

    class Meta:
        model = Lead
        fields = (
            "id", "nombre", "correo", "telefono", "interes", "mensaje", "fuente",
            "estado", "asignado_a", "creado_en", "actualizado_en",
        )
        read_only_fields = ("id", "estado", "creado_en", "actualizado_en")


class LeadFilters(serializers.Serializer):
    estado = serializers.ChoiceField(choices=Lead.Estado.choices, required=False, allow_blank=True)
    fuente = serializers.ChoiceField(choices=Lead.Fuente.choices, required=False, allow_blank=True)
    q = serializers.CharField(required=False, allow_blank=True, max_length=120)
