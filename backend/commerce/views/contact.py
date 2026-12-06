from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny

from commerce.models.contact import MensajeContacto


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = MensajeContacto
        fields = ("id", "nombre", "correo", "mensaje")
        extra_kwargs = {
            "nombre": {"write_only": True},
            "correo": {"write_only": True},
            "mensaje": {"write_only": True},
        }


class PublicContactCreate(generics.CreateAPIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)
    serializer_class = ContactMessageSerializer
