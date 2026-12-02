import re
from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from rest_framework import generics, serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from crm.auth import JWTAuthentication, issue_token


class PerfilCliente(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil_cliente",
    )
    nombre = models.CharField(max_length=120)
    correo = models.EmailField(unique=True)
    telefono = models.CharField(max_length=25, blank=True)


def validate_phone(phone):
    digits = re.sub(r"[^0-9]", "", phone)
    if phone and (not re.fullmatch(r"\+?[0-9][0-9 ()-]*", phone) or not 8 <= len(digits) <= 15):
        raise serializers.ValidationError("Ingresá un teléfono válido con 8 a 15 dígitos.")
    return phone


class CustomerJWTAuthentication(JWTAuthentication):
    token_type = "cliente"

    def get_active_user(self, pk):
        return get_user_model().objects.select_related("perfil_cliente").get(
            pk=pk, is_active=True, perfil_cliente__isnull=False,
        )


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


def customer_session(profile):
    return {
        "access": issue_token(profile.usuario, CustomerJWTAuthentication.token_type, timedelta(minutes=30)),
        "cliente": CustomerProfileSerializer(profile).data,
    }


class PublicCustomerView(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)


class CustomerSignupView(PublicCustomerView):
    def post(self, request):
        serializer = CustomerSignUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(customer_session(serializer.save()), status=status.HTTP_201_CREATED)


class CustomerLoginView(PublicCustomerView):
    def post(self, request):
        serializer = CustomerLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fields = serializer.validated_data
        profile = PerfilCliente.objects.select_related("usuario").filter(correo=fields["correo"].lower()).first()
        if profile is None:
            make_password(fields["password"])
        elif authenticate(request, username=profile.usuario.username, password=fields["password"]):
            return Response(customer_session(profile))
        return Response({"detail": "Correo o contraseña incorrectos."}, status=status.HTTP_401_UNAUTHORIZED)


class AuthenticatedCustomerView:
    authentication_classes = (CustomerJWTAuthentication,)
    permission_classes = (IsAuthenticated,)


class CustomerProfileView(AuthenticatedCustomerView, generics.RetrieveUpdateAPIView):
    serializer_class = CustomerProfileSerializer
    http_method_names = ("get", "patch", "head", "options")

    def get_object(self):
        return self.request.user.perfil_cliente


class CustomerQuoteList(AuthenticatedCustomerView, generics.ListAPIView):
    def get_queryset(self):
        return self.request.user.perfil_cliente.cotizaciones.select_related("producto", "sucursal")

    def get_serializer_class(self):
        from .quotes import CustomerQuoteSerializer

        return CustomerQuoteSerializer
