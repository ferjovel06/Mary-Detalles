from rest_framework import generics
from rest_framework.permissions import AllowAny

from commerce.models.branches import Sucursal
from commerce.permissions import IsCommerceAdmin
from commerce.serializers.branches import AdminBranchSerializer, SucursalPublicaSerializer


class SucursalesPublicasView(generics.ListAPIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)
    queryset = Sucursal.objects.filter(activa=True).prefetch_related("horarios")
    serializer_class = SucursalPublicaSerializer


class AdminBranchView:
    permission_classes = (IsCommerceAdmin,)
    queryset = Sucursal.objects.prefetch_related("horarios")
    serializer_class = AdminBranchSerializer


class AdminBranchList(AdminBranchView, generics.ListCreateAPIView):
    pass


class AdminBranchDetail(AdminBranchView, generics.RetrieveUpdateAPIView):
    pass
