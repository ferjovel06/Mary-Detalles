from django.urls import path

from crm.views.documentation import openapi_schema, swagger_ui
from crm.views.health import health
from crm.views.interactions import LeadInteractionsView
from crm.views.leads import LeadDetailView, LeadsView, SellerOptionsView
from crm.views.login import LoginView
from crm.views.metrics import MetricsView
from crm.views.pipeline import LeadStatusView

urlpatterns = [
    path("schema/", openapi_schema, name="openapi-schema"),
    path("docs/", swagger_ui, name="swagger-ui"),
    path("health/", health),
    path("auth/token/", LoginView.as_view()),
    path("vendedores/", SellerOptionsView.as_view()),
    path("leads/", LeadsView.as_view()),
    path("leads/<int:pk>/", LeadDetailView.as_view()),
    path("leads/<int:pk>/estado/", LeadStatusView.as_view()),
    path("leads/<int:pk>/interacciones/", LeadInteractionsView.as_view()),
    path("metricas/", MetricsView.as_view()),
]
