from django.db import IntegrityError, transaction
from django.utils.text import slugify
from rest_framework import serializers

from commerce.models.branches import Sucursal


class SucursalPublicaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sucursal
        fields = ("id", "slug", "nombre", "direccion", "horario", "telefono", "mapa_url")


class AdminBranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sucursal
        fields = ("id", "slug", "nombre", "direccion", "horario", "telefono", "mapa_url", "activa")
        read_only_fields = ("slug",)

    def create(self, validated_data):
        slug = slugify(validated_data["nombre"])
        if not slug:
            raise serializers.ValidationError({"nombre": "Ingresá un nombre que incluya letras o números."})
        try:
            with transaction.atomic():
                return super().create({**validated_data, "slug": slug})
        except IntegrityError:
            if Sucursal.objects.filter(slug=slug).exists():
                raise serializers.ValidationError({"nombre": "Ya existe una sucursal con ese identificador."})
            raise
