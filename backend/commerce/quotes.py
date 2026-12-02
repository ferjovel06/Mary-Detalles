from django.conf import settings
from django.db import models
from rest_framework import generics, serializers, status
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .access import IsCommerceStaff, scope_by_branch
from .customers import CustomerJWTAuthentication, validate_phone


class SolicitudCotizacion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_ATENCION = "en_atencion", "En atención"
        FINALIZADA = "finalizada", "Finalizada"

    nombre = models.CharField(max_length=120)
    telefono = models.CharField(max_length=25)
    sucursal = models.ForeignKey(
        "commerce.Sucursal", on_delete=models.PROTECT, related_name="cotizaciones",
    )
    producto = models.ForeignKey(
        "commerce.Producto", on_delete=models.PROTECT, related_name="cotizaciones",
    )
    cliente = models.ForeignKey(
        "commerce.PerfilCliente", null=True, blank=True, on_delete=models.SET_NULL, related_name="cotizaciones",
    )
    detalles = models.TextField(blank=True, max_length=2000)
    estado = models.CharField(
        max_length=12, choices=Estado.choices, default=Estado.PENDIENTE,
    )
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-creada_en", "-pk")

    def __str__(self):
        return f"Cotización {self.pk}"


class ObservacionSolicitud(models.Model):
    solicitud = models.ForeignKey(
        SolicitudCotizacion, on_delete=models.CASCADE, related_name="observaciones",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name="observaciones_cotizaciones",
    )
    fecha = models.DateTimeField(auto_now_add=True)
    nota = models.TextField(max_length=2000)

    class Meta:
        ordering = ("-fecha", "-pk")


class PublicQuoteSerializer(serializers.ModelSerializer):
    detalles = serializers.CharField(max_length=2000)

    class Meta:
        model = SolicitudCotizacion
        fields = ("nombre", "telefono", "sucursal", "producto", "detalles")

    def validate_telefono(self, telefono):
        return validate_phone(telefono)

    def validate(self, attrs):
        sucursal = attrs["sucursal"]
        producto = attrs["producto"]
        if not sucursal.activa:
            raise serializers.ValidationError({"sucursal": "La sucursal no está activa."})
        if not producto.activo or not producto.categoria.activa or producto.sucursal_id != sucursal.pk:
            raise serializers.ValidationError({
                "producto": "El producto no está disponible en la sucursal seleccionada.",
            })
        return attrs


class QuoteSerializer(serializers.ModelSerializer):
    sucursal_nombre = serializers.CharField(source="sucursal.nombre", read_only=True)
    producto_nombre = serializers.CharField(source="producto.nombre", read_only=True)

    class Meta:
        model = SolicitudCotizacion
        read_only_fields = (
            "id", "nombre", "telefono", "sucursal", "sucursal_nombre", "producto",
            "producto_nombre", "detalles", "creada_en", "actualizada_en",
        )
        fields = (*read_only_fields, "estado")

    def update(self, instance, validated_data):
        if "estado" in validated_data:
            instance.estado = validated_data["estado"]
            instance.save(update_fields=("estado", "actualizada_en"))
        return instance


class QuoteObservationSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.CharField(
        source="usuario.username", read_only=True, default=None,
    )

    class Meta:
        model = ObservacionSolicitud
        fields = ("id", "usuario", "usuario_nombre", "fecha", "nota")
        read_only_fields = ("id", "usuario", "fecha")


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


class CustomerQuoteSerializer(serializers.ModelSerializer):
    sucursal = serializers.CharField(source="sucursal.nombre", read_only=True)
    producto = serializers.CharField(source="producto.nombre", read_only=True)

    class Meta:
        model = SolicitudCotizacion
        fields = ("id", "sucursal", "producto", "detalles", "estado", "creada_en")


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


class QuoteListFilters(serializers.Serializer):
    sucursal = serializers.IntegerField(min_value=1, required=False)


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
