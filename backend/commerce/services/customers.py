from datetime import timedelta

from commerce.authentication import CustomerJWTAuthentication
from commerce.serializers.customers import CustomerProfileSerializer
from crm.authentication import issue_token


def customer_session(profile):
    return {
        "access": issue_token(profile.usuario, CustomerJWTAuthentication.token_type, timedelta(minutes=30)),
        "cliente": CustomerProfileSerializer(profile).data,
    }
