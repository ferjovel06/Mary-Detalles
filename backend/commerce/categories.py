from django.db import IntegrityError, models, transaction
from django.db.models.functions import Lower
from django.db.models.deletion import ProtectedError
from rest_framework import generics, serializers
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny

from .access import IsCommerceAdmin


class Categoria(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(max_length=500, blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ("nombre", "pk")
        verbose_name = "categoría"
        verbose_name_plural = "categorías"
        constraints = [models.UniqueConstraint(Lower("nombre"), name="commerce_categoria_nombre_unico")]

    def __str__(self):
        return self.nombre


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


class PublicCategoryList(generics.ListAPIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)
    queryset = Categoria.objects.filter(activa=True)
    serializer_class = CategorySerializer


class AdminCategoryMixin:
    permission_classes = (IsCommerceAdmin,)
    queryset = Categoria.objects.all()
    serializer_class = CategorySerializer

    def save_category(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError as exc:
            raise ValidationError({"nombre": "Ya existe una categoría con este nombre."}) from exc


class AdminCategoryList(AdminCategoryMixin, generics.ListCreateAPIView):
    def perform_create(self, serializer):
        self.save_category(serializer)


class AdminCategoryDetail(AdminCategoryMixin, generics.RetrieveUpdateDestroyAPIView):
    def perform_update(self, serializer):
        self.save_category(serializer)

    def perform_destroy(self, instance):
        try:
            with transaction.atomic():
                instance.delete()
        except (ProtectedError, IntegrityError) as exc:
            raise ValidationError({"categoria": "Reasigná los productos o desactivá la categoría."}) from exc
