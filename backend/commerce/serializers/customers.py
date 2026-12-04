from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers
from uuid import uuid4

from commerce.models.customers import PerfilCliente
from commerce.validators.customers import validate_phone


class CustomerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = PerfilCliente
        fields = ("nombre", "correo", "telefono")
        read_only_fields = ("correo",)

    def validate_telefono(self, value):
        return validate_phone(value)


class CustomerSignUpSerializer(CustomerProfileSerializer):
    correo = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    class Meta(CustomerProfileSerializer.Meta):
        fields = (*CustomerProfileSerializer.Meta.fields, "password")

    def validate_correo(self, value):
        email = value.lower()
        if PerfilCliente.objects.filter(correo=email).exists():
            raise serializers.ValidationError("Ya existe una cuenta con este correo.")
        return email

    def validate(self, attrs):
        candidate = get_user_model()(first_name=attrs["nombre"], email=attrs["correo"])
        try:
            validate_password(attrs["password"], candidate)
        except ValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages}) from exc
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        try:
            with transaction.atomic():
                user = get_user_model().objects.create_user(
                    username=f"cliente-{uuid4().hex}", email=validated_data["correo"], password=password,
                )
                return PerfilCliente.objects.create(usuario=user, **validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError({"correo": "Ya existe una cuenta con este correo."}) from exc


class CustomerLoginSerializer(serializers.Serializer):
    correo = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
