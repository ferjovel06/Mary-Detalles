from django.db import transaction
from django.db.models import Q
from rest_framework import generics, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Lead
from .permissions import SELLER, IsCRMUser, active_sellers, get_crm_role, visible_leads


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


class LeadsView(generics.ListCreateAPIView):
    queryset = Lead.objects.select_related("asignado_a")
    serializer_class = LeadSerializer
    permission_classes = [IsCRMUser]

    def get_queryset(self):
        filters = LeadFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        params = filters.validated_data
        leads = visible_leads(self.request.user, super().get_queryset())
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
        leads = visible_leads(self.request.user, super().get_queryset())
        if self.request.method == "PUT":
            return leads.select_for_update(of=("self",))
        return leads

    @transaction.atomic
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})
