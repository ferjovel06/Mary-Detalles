from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from commerce.models.branches import Sucursal
from commerce.models.catalog import Producto
from commerce.models.categories import Categoria
from commerce.permissions import get_seller_branch, is_commerce_admin
from commerce.serializers.branches import SucursalPublicaSerializer
from commerce.validators.catalog import validate_photo_urls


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


class ProductPhotoSerializer(serializers.Serializer):
    foto = serializers.FileField()
