from django.db import transaction
from django.db.models import Q
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied

from commerce.permissions import IsCommerceAdmin
from commerce.serializers.accounts import CuentaSerializer
from commerce.services.accounts import ROLE_GROUPS, User


class CuentaViewMixin:
    permission_classes = (IsCommerceAdmin,)
    serializer_class = CuentaSerializer

    def get_queryset(self):
        staff = User.objects.filter(groups__name__in=ROLE_GROUPS.values())
        queryset = (
            User.objects.filter(Q(is_superuser=True) | Q(pk__in=staff.values("pk")))
            .select_related("perfil_sucursal__sucursal")
            .prefetch_related("groups")
            .order_by("username", "pk")
        )
        if self.request.method == "PATCH":
            queryset = queryset.select_for_update(of=("self",))
        return queryset


class CuentasView(CuentaViewMixin, generics.ListCreateAPIView):
    pass


class CuentaDetailView(CuentaViewMixin, generics.RetrieveUpdateAPIView):
    http_method_names = ("get", "patch", "head", "options")

    def get_object(self):
        user = super().get_object()
        if self.request.method == "PATCH" and user.is_superuser and user.pk != self.request.user.pk:
            raise PermissionDenied("Solo el superusuario puede editar su propia cuenta.")
        return user

    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)
