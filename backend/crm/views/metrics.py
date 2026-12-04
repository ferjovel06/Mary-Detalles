from rest_framework.response import Response
from rest_framework.views import APIView

from crm.permissions import IsCRMUser, visible_leads
from crm.services.metrics import lead_metrics


class MetricsView(APIView):
    permission_classes = [IsCRMUser]

    def get(self, request):
        return Response(lead_metrics(visible_leads(request.user)))
