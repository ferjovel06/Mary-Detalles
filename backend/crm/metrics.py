from collections import Counter

from django.db.models import Count
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Lead
from .permissions import IsCRMAdministrator


def lead_metrics():
    counts = (
        Lead.objects.order_by().values_list("estado", "fuente").annotate(total=Count("pk"))
    )
    by_status = Counter()
    by_source = Counter()
    for estado, fuente, count in counts:
        by_status[estado] += count
        by_source[fuente] += count

    total = by_status.total()
    won = by_status[Lead.Estado.GANADO]
    return {
        "total": total,
        "por_estado": {estado: by_status[estado] for estado in Lead.Estado.values},
        "por_fuente": {fuente: by_source[fuente] for fuente in Lead.Fuente.values},
        "tasa_conversion": round(100 * won / total, 2) if total else 0,
    }


class MetricsView(APIView):
    permission_classes = [IsCRMAdministrator]

    def get(self, request):
        return Response(lead_metrics())
