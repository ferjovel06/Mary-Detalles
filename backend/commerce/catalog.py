from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.validators import MinValueValidator, URLValidator
from django.db import models, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .access import IsCommerceStaff, get_seller_branch, is_commerce_admin, scope_by_branch
from .branches import Sucursal, SucursalPublicaSerializer
from .categories import Categoria
from .images import PHOTO_URL_PREFIX, is_catalog_photo_url, store_catalog_photo, validate_uploaded_photo


validate_http_url = URLValidator(schemes=("http", "https"))


def validate_photo_urls(value):
    if not isinstance(value, list):
        raise ValidationError("Las fotos deben ser una lista de enlaces HTTP o HTTPS.")
    for url in value:
        if not isinstance(url, str):
            raise ValidationError("Cada foto debe ser un enlace HTTP o HTTPS.")
        if not is_catalog_photo_url(url):
            validate_http_url(url)


class Producto(models.Model):
    sucursal = models.ForeignKey("commerce.Sucursal", on_delete=models.PROTECT, related_name="productos")
    nombre = models.CharField(max_length=180)
    descripcion = models.TextField()
    categoria = models.ForeignKey("commerce.Categoria", on_delete=models.PROTECT, related_name="productos")
    ocasion = models.CharField(max_length=100)
    fotos = models.JSONField(default=list, blank=True, validators=[validate_photo_urls])
    precio_orientativo = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
    )
    personalizacion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)
    destacado = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("nombre", "pk")
        constraints = [
            models.CheckConstraint(
                condition=Q(precio_orientativo__gte=0) | Q(precio_orientativo__isnull=True),
                name="commerce_producto_precio_no_negativo",
            ),
        ]

    def __str__(self):
        return self.nombre


class PublicProductSerializer(serializers.ModelSerializer):
    sucursal = SucursalPublicaSerializer(read_only=True)
    categoria = serializers.CharField(source="categoria.nombre", read_only=True)

    class Meta:
        model = Producto
        fields = (
            "id", "nombre", "descripcion", "categoria", "ocasion", "fotos",
            "precio_orientativo", "personalizacion", "activo", "destacado", "sucursal",
        )


class ProductBranchField(serializers.IntegerField):
    def to_representation(self, value):
        return SucursalPublicaSerializer(value).data


class ActiveCategoryField(serializers.SlugRelatedField):
    def to_internal_value(self, data):
        name = serializers.CharField(max_length=100).run_validation(data)
        try:
            return self.get_queryset().get(nombre__iexact=name)
        except Categoria.DoesNotExist as exc:
            raise serializers.ValidationError("Seleccioná una categoría activa.") from exc


class StaffProductSerializer(PublicProductSerializer):
    sucursal = ProductBranchField(min_value=1, required=False)
    categoria = ActiveCategoryField(slug_field="nombre", queryset=Categoria.objects.filter(activa=True))
    fotos = serializers.JSONField(required=False, validators=[validate_photo_urls])

    def validate(self, attrs):
        user = self.context["request"].user
        branch_id = attrs.get("sucursal")
        if is_commerce_admin(user):
            if branch_id is None:
                if self.instance is None:
                    raise serializers.ValidationError({"sucursal": "Selecciona una sucursal."})
                return attrs
            branch = Sucursal.objects.filter(pk=branch_id, activa=True).first()
            if branch is None:
                raise serializers.ValidationError({"sucursal": "Selecciona una sucursal activa."})
            attrs["sucursal"] = branch
        else:
            branch = get_seller_branch(user)
            if branch_id is not None and branch_id != branch.pk:
                raise PermissionDenied("Solo puedes gestionar productos de tu sucursal.")
            if self.instance is None or branch_id is not None:
                attrs["sucursal"] = branch
        return attrs


class ProductFilters(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True, max_length=180)
    categoria = serializers.CharField(required=False, allow_blank=True, max_length=100)
    ocasion = serializers.CharField(required=False, allow_blank=True, max_length=100)
    sucursal = serializers.CharField(required=False, allow_blank=True, max_length=120)
    destacado = serializers.BooleanField(required=False)


class ProductFiltersMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        filters = ProductFilters(data=self.request.query_params.dict())
        filters.is_valid(raise_exception=True)
        params = filters.validated_data

        if query := params.get("q"):
            queryset = queryset.filter(
                Q(nombre__icontains=query) | Q(descripcion__icontains=query)
            )
        if category := params.get("categoria"):
            queryset = queryset.filter(categoria__nombre__iexact=category)
        if occasion := params.get("ocasion"):
            queryset = queryset.filter(ocasion__iexact=occasion)
        if branch := params.get("sucursal"):
            queryset = queryset.filter(sucursal__slug=branch)
        if "destacado" in params:
            queryset = queryset.filter(destacado=params["destacado"])
        return queryset


class PublicProductMixin:
    authentication_classes = ()
    permission_classes = (AllowAny,)
    serializer_class = PublicProductSerializer
    queryset = Producto.objects.select_related("sucursal", "categoria")

    def get_queryset(self):
        return super().get_queryset().filter(activo=True, sucursal__activa=True, categoria__activa=True)


class PublicProductListView(ProductFiltersMixin, PublicProductMixin, generics.ListAPIView):
    pass


class PublicProductDetailView(PublicProductMixin, generics.RetrieveAPIView):
    pass


class StaffProductMixin:
    permission_classes = (IsCommerceStaff,)
    serializer_class = StaffProductSerializer
    queryset = Producto.objects.select_related("sucursal", "categoria")

    def get_queryset(self):
        return scope_by_branch(super().get_queryset(), self.request.user)


class StaffProductListView(ProductFiltersMixin, StaffProductMixin, generics.ListCreateAPIView):
    @transaction.atomic
    def perform_create(self, serializer):
        from .prices import record_catalog_change

        product = serializer.save()
        record_catalog_change(product, self.request.user, "creado")


class StaffProductDetailView(StaffProductMixin, generics.RetrieveAPIView):
    @transaction.atomic
    def patch(self, request, pk):
        from .prices import propose_price, record_catalog_change

        queryset = self.get_queryset().select_related(None).select_for_update()
        product = get_object_or_404(queryset, pk=pk)
        self.check_object_permissions(request, product)

        serializer = self.get_serializer(product, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        changes = serializer.validated_data
        previous_price = product.precio_orientativo
        was_active = product.activo
        requested_price = changes.get("precio_orientativo", previous_price)
        price_changed = requested_price != previous_price
        is_admin = is_commerce_admin(request.user)
        if price_changed and not is_admin:
            propose_price(product, requested_price, request.user)
            changes.pop("precio_orientativo")

        changed_fields = [field for field, value in changes.items() if getattr(product, field) != value]
        if changed_fields:
            product = serializer.save()
            action = "desactivado" if was_active and not product.activo else "editado"
            record_catalog_change(product, request.user, action, {"campos": changed_fields})
        if price_changed and is_admin:
            record_catalog_change(product, request.user, "precio_publicado", {
                "precio_anterior": str(previous_price) if previous_price is not None else None,
                "precio_nuevo": str(product.precio_orientativo) if product.precio_orientativo is not None else None,
            })
        return Response(serializer.data)


class ProductPhotoSerializer(serializers.Serializer):
    foto = serializers.FileField()


class StaffProductPhotoView(StaffProductMixin, generics.GenericAPIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, pk):
        from .prices import record_catalog_change

        queryset = self.get_queryset().select_related(None)
        product = get_object_or_404(queryset, pk=pk)
        self.check_object_permissions(request, product)
        input_serializer = ProductPhotoSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        upload = input_serializer.validated_data["foto"]
        try:
            extension = validate_uploaded_photo(upload)
        except serializers.ValidationError as exc:
            raise serializers.ValidationError({"foto": exc.detail}) from exc

        saved_name = None
        try:
            with transaction.atomic():
                product = get_object_or_404(queryset.select_for_update(), pk=pk)
                self.check_object_permissions(request, product)
                saved_name = store_catalog_photo(upload, extension)
                photo_url = PHOTO_URL_PREFIX + saved_name.rsplit("/", 1)[1] + "/"
                product.fotos = [*product.fotos, photo_url]
                product.save(update_fields=("fotos", "actualizado_en"))
                record_catalog_change(product, request.user, "editado", {"campos": ["fotos"]})
        except Exception:
            if saved_name is not None:
                default_storage.delete(saved_name)
            raise
        return Response(self.get_serializer(product).data)
