from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from crm.models.interactions import Interaccion
from crm.models.leads import Lead
from crm.permissions import IsCRMUser, require_assigned_lead, visible_leads
from crm.serializers.leads import LeadSerializer
from crm.serializers.pipeline import LeadStatusSerializer


ALLOWED_TRANSITIONS = {
    Lead.Estado.NUEVO: (Lead.Estado.CONTACTADO, Lead.Estado.PERDIDO),
    Lead.Estado.CONTACTADO: (Lead.Estado.COTIZADO, Lead.Estado.PERDIDO),
    Lead.Estado.COTIZADO: (Lead.Estado.GANADO, Lead.Estado.PERDIDO),
}


class LeadStatusView(APIView):
    permission_classes = [IsCRMUser]

    def patch(self, request, pk):
        leads = visible_leads(request.user).filter(pk=pk)
        details = visible_leads(request.user, include_unassigned=True).select_related("asignado_a")
        lead = get_object_or_404(details, pk=pk)
        require_assigned_lead(request.user, lead)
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
                changed_at = timezone.now()
                updated = leads.filter(estado=lead.estado).update(
                    estado=estado, actualizado_en=changed_at,
                )
                if updated:
                    Interaccion.objects.create(
                        lead=lead, tipo=Interaccion.Tipo.CAMBIO_ESTADO,
                        nota=f"De {lead.get_estado_display()} a {Lead.Estado(estado).label}.",
                        fecha=changed_at, registrada_por=request.user,
                    )
                    lead = details.get(pk=pk)
                    break

            lead = get_object_or_404(details, pk=pk)
            require_assigned_lead(request.user, lead)

        return Response(LeadSerializer(lead).data)
