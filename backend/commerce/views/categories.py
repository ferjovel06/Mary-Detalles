from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny

from commerce.models.categories import Categoria
from commerce.permissions import IsCommerceAdmin
from commerce.serializers.categories import CategorySerializer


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
