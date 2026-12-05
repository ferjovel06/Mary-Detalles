from django.db.models import Q
from django.utils.timezone import localdate
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny

from commerce.models import Promocion


class PublicPromotionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Promocion
        fields = ("id", "titulo", "descripcion", "inicio", "fin", "demostrativa")


class PublicPromotionList(generics.ListAPIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)
    serializer_class = PublicPromotionSerializer

    def get_queryset(self):
        today = localdate()
        return Promocion.objects.filter(Q(demostrativa=True) | Q(inicio__lte=today, fin__gte=today))
