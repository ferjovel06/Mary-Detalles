from rest_framework import serializers

from crm.models.leads import Lead


class LeadStatusSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=Lead.Estado.choices)
