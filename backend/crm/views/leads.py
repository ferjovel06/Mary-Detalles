from django.db import transaction
from django.db.models import Q
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from crm.models.leads import Lead
from crm.permissions import (
    SELLER, IsCRMAdministrator, IsCRMUser, active_sellers, get_crm_role, visible_leads,
)
from crm.serializers.leads import LeadFilters, LeadSerializer


class SellerOptionsView(APIView):
    permission_classes = [IsCRMAdministrator]

    def get(self, request):
        usernames = active_sellers().order_by("username").values_list("username", flat=True)
        return Response(list(usernames))


class LeadsView(generics.ListCreateAPIView):
    queryset = Lead.objects.select_related("asignado_a")
    serializer_class = LeadSerializer
    permission_classes = [IsCRMUser]

    def get_queryset(self):
        filters = LeadFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        params = filters.validated_data
        leads = visible_leads(self.request.user, super().get_queryset(), include_unassigned=True)
        for field in ("estado", "fuente"):
            if params.get(field):
                leads = leads.filter(**{field: params[field]})
        if query := params.get("q"):
            leads = leads.filter(
                Q(nombre__icontains=query) | Q(correo__icontains=query)
                | Q(telefono__icontains=query) | Q(interes__icontains=query)
            )
        return leads

    def perform_create(self, serializer):
        if get_crm_role(self.request.user) == SELLER:
            serializer.save(asignado_a=self.request.user)
        else:
            super().perform_create(serializer)


class LeadDetailView(generics.RetrieveUpdateAPIView):
    queryset = Lead.objects.select_related("asignado_a")
    serializer_class = LeadSerializer
    permission_classes = [IsCRMUser]
    http_method_names = ("get", "put", "head", "options")

    def get_queryset(self):
        leads = visible_leads(self.request.user, super().get_queryset(), include_unassigned=True)
        if self.request.method == "PUT":
            return leads.select_for_update(of=("self",))
        return leads

    @transaction.atomic
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)
