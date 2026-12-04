from django.contrib.auth import get_user_model

from crm.authentication import JWTAuthentication


class CustomerJWTAuthentication(JWTAuthentication):
    token_type = "cliente"

    def get_active_user(self, pk):
        return get_user_model().objects.select_related("perfil_cliente").get(
            pk=pk, is_active=True, perfil_cliente__isnull=False,
        )
