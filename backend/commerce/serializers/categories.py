from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from commerce.models.categories import Categoria


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ("id", "nombre", "descripcion", "activa")

    def validate_nombre(self, name):
        duplicate = Categoria.objects.filter(nombre__iexact=name)
        if self.instance:
            duplicate = duplicate.exclude(pk=self.instance.pk)
        if duplicate.exists():
            raise ValidationError("Ya existe una categoría con este nombre.")
        return name
