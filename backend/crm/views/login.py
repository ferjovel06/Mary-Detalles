from datetime import timedelta
from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from crm.authentication import issue_token
from crm.permissions import get_crm_role
from crm.serializers.login import LoginInput


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        data = LoginInput(data=request.data)
        data.is_valid(raise_exception=True)
        user = authenticate(request=request, **data.validated_data)
        if user is None:
            return Response(
                {"detail": "Usuario o contraseña incorrectos."},
                status=status.HTTP_401_UNAUTHORIZED,
                headers={"WWW-Authenticate": "Bearer"},
            )
        role = get_crm_role(user)
        if role is None:
            raise PermissionDenied("La cuenta no tiene un rol en el CRM.")
        return Response({
            "access": issue_token(user, "access", timedelta(minutes=30)),
            "usuario": {"username": user.get_username(), "rol": role},
        })
