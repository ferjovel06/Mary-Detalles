from django.core.files.storage import default_storage
from django.db import IntegrityError, transaction
from django.utils.text import slugify
from rest_framework import serializers

from commerce.models.branches import Sucursal
from commerce.services.branches import normalize_branch_phone, normalize_hours
from commerce.services.images import PHOTO_URL_PREFIX, store_catalog_photo, validate_uploaded_photo


class SucursalPublicaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sucursal
        fields = ("id", "slug", "nombre", "direccion", "horario", "telefono", "mapa_url", "foto_url")


class AdminBranchSerializer(serializers.ModelSerializer):
    foto = serializers.FileField(required=False, write_only=True)

    class Meta:
        model = Sucursal
        fields = (*SucursalPublicaSerializer.Meta.fields, "activa", "foto")
        read_only_fields = ("slug",)

    def validate_horario(self, value):
        return normalize_hours(value)

    def validate_telefono(self, value):
        return normalize_branch_phone(value)

    def save_with_photo(self, save, validated_data):
        photo = validated_data.pop("foto", None)
        if photo is None:
            return save(validated_data)
        filename = store_catalog_photo(photo, validate_uploaded_photo(photo))
        validated_data["foto_url"] = f"{PHOTO_URL_PREFIX}{filename.rsplit('/', 1)[-1]}/"
        try:
            return save(validated_data)
        except Exception:
            default_storage.delete(filename)
            raise

    def create(self, validated_data):
        slug = slugify(validated_data["nombre"])
        if not slug:
            raise serializers.ValidationError({"nombre": "Ingresá un nombre que incluya letras o números."})
        try:
            with transaction.atomic():
                return self.save_with_photo(super().create, {**validated_data, "slug": slug})
        except IntegrityError:
            if Sucursal.objects.filter(slug=slug).exists():
                raise serializers.ValidationError({"nombre": "Ya existe una sucursal con ese identificador."})
            raise

    def update(self, instance, validated_data):
        save = super().update
        return self.save_with_photo(lambda data: save(instance, data), validated_data)
