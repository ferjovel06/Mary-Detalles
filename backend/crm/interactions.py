from rest_framework import generics, serializers
from rest_framework.generics import get_object_or_404

from .models import Interaccion
from .permissions import IsCRMUser, visible_leads


class InteraccionSerializer(serializers.ModelSerializer):
    registrada_por = serializers.SlugRelatedField(
        slug_field="username", read_only=True, allow_null=True,
    )

    class Meta:
        model = Interaccion
        fields = ("id", "lead", "tipo", "nota", "fecha", "registrada_por")
        read_only_fields = ("id", "lead")


class LeadInteractionsView(generics.ListCreateAPIView):
    serializer_class = InteraccionSerializer
    permission_classes = (IsCRMUser,)
    pagination_class = None

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.lead = get_object_or_404(visible_leads(request.user), pk=kwargs["pk"])

    def get_queryset(self):
        return self.lead.interacciones.select_related("registrada_por")

    def perform_create(self, serializer):
        serializer.save(lead=self.lead, registrada_por=self.request.user)
