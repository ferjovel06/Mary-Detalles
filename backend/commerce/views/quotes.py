from rest_framework import generics, status
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from commerce.authentication import CustomerJWTAuthentication
from commerce.models.quotes import SolicitudCotizacion
from commerce.permissions import IsCommerceStaff, scope_by_branch
from commerce.serializers.quotes import (
    PublicQuoteSerializer,
    QuoteListFilters,
    QuoteObservationSerializer,
    QuoteSerializer,
)


class PublicQuoteCreate(generics.CreateAPIView):
    authentication_classes = (CustomerJWTAuthentication,)
    permission_classes = (AllowAny,)
    serializer_class = PublicQuoteSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cliente = request.user.perfil_cliente if request.user.is_authenticated else None
        solicitud = serializer.save(cliente=cliente)
        return Response(
            {"id": solicitud.pk, "estado": solicitud.estado},
            status=status.HTTP_201_CREATED,
        )


class ScopedQuoteView(generics.GenericAPIView):
    permission_classes = (IsCommerceStaff,)
    serializer_class = QuoteSerializer

    def get_queryset(self):
        solicitudes = SolicitudCotizacion.objects.select_related("sucursal", "producto")
        return scope_by_branch(solicitudes, self.request.user)


class QuoteList(ScopedQuoteView, generics.ListAPIView):
    def get_queryset(self):
        filters = QuoteListFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return super().get_queryset().filter(**filters.validated_data)


class QuoteDetail(ScopedQuoteView, generics.RetrieveUpdateAPIView):
    http_method_names = ("get", "patch", "head", "options")


class QuoteObservationListCreate(generics.ListCreateAPIView):
    permission_classes = (IsCommerceStaff,)
    serializer_class = QuoteObservationSerializer

    def get_solicitud(self):
        solicitudes = scope_by_branch(SolicitudCotizacion.objects.all(), self.request.user)
        return get_object_or_404(solicitudes, pk=self.kwargs["pk"])

    def get_queryset(self):
        return self.get_solicitud().observaciones.select_related("usuario")

    def create(self, request, *args, **kwargs):
        solicitud = self.get_solicitud()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(solicitud=solicitud, usuario=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
