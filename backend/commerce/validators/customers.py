import re
from rest_framework import serializers


def validate_phone(phone):
    digits = re.sub(r"[^0-9]", "", phone)
    if phone and (not re.fullmatch(r"\+?[0-9][0-9 ()-]*", phone) or not 8 <= len(digits) <= 15):
        raise serializers.ValidationError("Ingresá un teléfono válido con 8 a 15 dígitos.")
    return phone
