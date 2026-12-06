from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from commerce.models.catalog import Producto
from commerce.permissions import IsCommerceStaff, is_commerce_admin, scope_by_branch
from commerce.serializers.catalog import (
    ProductFilters,
    ProductPhotoSerializer,
    PublicProductSerializer,
    StaffProductSerializer,
)
from commerce.services.images import PHOTO_URL_PREFIX, store_catalog_photo, validate_uploaded_photo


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
    queryset = Producto.objects.select_related("sucursal", "categoria").prefetch_related("sucursal__horarios")

    def get_queryset(self):
        return super().get_queryset().filter(activo=True, sucursal__activa=True, categoria__activa=True)


class PublicProductListView(ProductFiltersMixin, PublicProductMixin, generics.ListAPIView):
    pass


class PublicProductDetailView(PublicProductMixin, generics.RetrieveAPIView):
    pass


class StaffProductMixin:
    permission_classes = (IsCommerceStaff,)
    serializer_class = StaffProductSerializer
    queryset = Producto.objects.select_related("sucursal", "categoria").prefetch_related("sucursal__horarios")

    def get_queryset(self):
        return scope_by_branch(super().get_queryset(), self.request.user)


class StaffProductListView(ProductFiltersMixin, StaffProductMixin, generics.ListCreateAPIView):
    @transaction.atomic
    def perform_create(self, serializer):
        from commerce.services.prices import record_catalog_change

        product = serializer.save()
        record_catalog_change(product, self.request.user, "creado")


class StaffProductDetailView(StaffProductMixin, generics.RetrieveAPIView):
    @transaction.atomic
    def patch(self, request, pk):
        from commerce.services.prices import propose_price, record_catalog_change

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


class StaffProductPhotoView(StaffProductMixin, generics.GenericAPIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, pk):
        from commerce.services.prices import record_catalog_change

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
