from django.db import transaction
from rest_framework import generics
from rest_framework.generics import get_object_or_404

from crm.permissions import IsCRMUser, require_assigned_lead, visible_leads
from crm.serializers.interactions import InteraccionSerializer


class LeadInteractionsView(generics.ListCreateAPIView):
    serializer_class = InteraccionSerializer
    permission_classes = (IsCRMUser,)
    pagination_class = None

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.lead = get_object_or_404(
            visible_leads(request.user, include_unassigned=True), pk=kwargs["pk"],
        )

    def get_queryset(self):
        return self.lead.interacciones.select_related("registrada_por")

    def perform_create(self, serializer):
        with transaction.atomic():
            leads = visible_leads(self.request.user, include_unassigned=True).select_for_update()
            lead = get_object_or_404(leads, pk=self.lead.pk)
            require_assigned_lead(self.request.user, lead)
            serializer.save(lead=lead, registrada_por=self.request.user)
