from django.contrib import admin
from django.urls import include, path

from crm.api import LeadDetailView, LeadsView, health
from crm.documentation import openapi_schema, swagger_ui
from crm.interactions import LeadInteractionsView
from crm.login import LoginView
from crm.metrics import MetricsView
from crm.pipeline import LeadStatusView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", openapi_schema, name="openapi-schema"),
    path("api/docs/", swagger_ui, name="swagger-ui"),
    path("api/health/", health),
    path("api/auth/token/", LoginView.as_view()),
    path("api/leads/", LeadsView.as_view()),
    path("api/leads/<int:pk>/", LeadDetailView.as_view()),
    path("api/leads/<int:pk>/estado/", LeadStatusView.as_view()),
    path("api/leads/<int:pk>/interacciones/", LeadInteractionsView.as_view()),
    path("api/metricas/", MetricsView.as_view()),
    path("api/comercio/", include("commerce.urls")),
]
