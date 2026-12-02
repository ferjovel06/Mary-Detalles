from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

from .branches import PerfilSucursal, Sucursal


def is_commerce_admin(user):
    return (
        user.is_authenticated and user.is_active
        and (user.is_superuser or user.groups.filter(name="Administrador").exists())
    )


def get_seller_branch(user):
    if user.is_authenticated and user.is_active and user.groups.filter(name="Vendedor").exists():
        branch = Sucursal.objects.filter(perfiles__user=user, activa=True).first()
        if branch is not None:
            return branch
    raise PermissionDenied("Se requiere una cuenta de vendedor con una sucursal activa asignada.")


def scope_by_branch(queryset, user):
    if is_commerce_admin(user):
        return queryset
    return queryset.filter(sucursal_id=get_seller_branch(user).pk)


def is_branch_seller(user):
    return (
        user.is_authenticated
        and not is_commerce_admin(user)
        and user.groups.filter(name="Vendedor").exists()
        and PerfilSucursal.objects.filter(user=user).exists()
    )


class IsCommerceStaff(BasePermission):
    def has_permission(self, request, view):
        if is_commerce_admin(request.user):
            return True
        try:
            get_seller_branch(request.user)
        except PermissionDenied:
            return False
        return True


class IsCommerceAdmin(BasePermission):
    def has_permission(self, request, view):
        return is_commerce_admin(request.user)
