from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from commerce.authentication import CustomerJWTAuthentication
from commerce.models.customers import PerfilCliente
from commerce.serializers.customers import (
    CustomerLoginSerializer,
    CustomerProfileSerializer,
    CustomerSignUpSerializer,
)
from commerce.services.customers import customer_session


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
        from commerce.serializers.quotes import CustomerQuoteSerializer

        return CustomerQuoteSerializer
