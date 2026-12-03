from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .api import LeadSerializer
from .models import Lead
from .permissions import IsCRMUser, visible_leads


ALLOWED_TRANSITIONS = {
    Lead.Estado.NUEVO: (Lead.Estado.CONTACTADO,),
    Lead.Estado.CONTACTADO: (Lead.Estado.COTIZADO,),
    Lead.Estado.COTIZADO: (Lead.Estado.GANADO, Lead.Estado.PERDIDO),
}


class LeadStatusSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=Lead.Estado.choices)


class LeadStatusView(APIView):
    permission_classes = [IsCRMUser]

    def patch(self, request, pk):
        leads = visible_leads(request.user).filter(pk=pk)
        details = leads.select_related("asignado_a")
        lead = get_object_or_404(details)
        payload = LeadStatusSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        estado = payload.validated_data["estado"]

        while lead.estado != estado:
            if estado not in ALLOWED_TRANSITIONS.get(lead.estado, ()):
                raise serializers.ValidationError({
                    "estado": [f"No se puede cambiar el estado de {lead.estado} a {estado}."],
                })

            # Compara el estado leído para resolver cambios simultáneos.
            with transaction.atomic():
                updated = leads.filter(estado=lead.estado).update(
                    estado=estado, actualizado_en=timezone.now(),
                )
                if updated:
                    lead = details.get()
                    break

            lead = get_object_or_404(details)

        return Response(LeadSerializer(lead).data)
