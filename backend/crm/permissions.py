from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied

from crm.models.leads import Lead


ADMINISTRATOR = "administrador"


SELLER = "vendedor"


ADMINISTRATOR_GROUP = "Administrador"


SELLER_GROUP = "Vendedor"


def get_crm_role(user):
    if user is None or not user.is_authenticated or not user.is_active:
        return None
    if user.is_superuser:
        return ADMINISTRATOR

    groups = set(user.groups.values_list("name", flat=True))
    if ADMINISTRATOR_GROUP in groups:
        return ADMINISTRATOR
    if SELLER_GROUP in groups:
        return SELLER
    return None


def active_sellers():
    return get_user_model().objects.filter(
        is_active=True, is_superuser=False, groups__name=SELLER_GROUP,
    ).exclude(groups__name=ADMINISTRATOR_GROUP)


def visible_leads(user, queryset=None, *, include_unassigned=False):
    leads = Lead.objects.all() if queryset is None else queryset
    role = get_crm_role(user)
    if role == ADMINISTRATOR:
        return leads
    if role == SELLER:
        if include_unassigned:
            return leads.filter(Q(asignado_a=user) | Q(asignado_a__isnull=True))
        return leads.filter(asignado_a=user)
    return leads.none()


def require_assigned_lead(user, lead):
    if get_crm_role(user) == SELLER and lead.asignado_a_id != user.pk:
        raise PermissionDenied("Esta acción requiere un lead asignado a tu cuenta.")


class IsCRMUser(BasePermission):
    message = "La cuenta no tiene un rol en el CRM."

    def has_permission(self, request, view):
        return get_crm_role(request.user) is not None


class IsCRMAdministrator(BasePermission):
    message = "Se requiere el rol de administrador del CRM."

    def has_permission(self, request, view):
        return get_crm_role(request.user) == ADMINISTRATOR
