from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from rest_framework import generics, serializers
from rest_framework.exceptions import PermissionDenied

from .access import IsCommerceAdmin
from .branches import PerfilSucursal, Sucursal


User = get_user_model()
ROLE_GROUPS = {"administrador": "Administrador", "vendedor": "Vendedor"}


def account_role(user):
    group_names = {group.name for group in user.groups.all()}
    if user.is_superuser or ROLE_GROUPS["administrador"] in group_names:
        return "administrador"
    return "vendedor"


class CuentaSerializer(serializers.ModelSerializer):
    rol = serializers.ChoiceField(choices=tuple(ROLE_GROUPS), write_only=True)
    sucursal = serializers.PrimaryKeyRelatedField(
        queryset=Sucursal.objects.all(), allow_null=True, required=False, write_only=True,
    )
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    class Meta:
        model = User
        fields = (
            "id", "username", "first_name", "last_name", "email", "rol", "sucursal", "is_active",
            "password",
        )
        read_only_fields = ("id",)

    def to_internal_value(self, data):
        username = data.get("username") if hasattr(data, "get") else None
        if isinstance(username, str):
            data = data.copy()
            data["username"] = User.normalize_username(username)
        return super().to_internal_value(data)

    def to_representation(self, user):
        data = super().to_representation(user)
        rol = account_role(user)
        perfil = getattr(user, "perfil_sucursal", None)
        data["rol"] = rol
        data["sucursal"] = perfil.sucursal_id if rol == "vendedor" and perfil else None
        return data

    def validate(self, attrs):
        user = self.instance
        previous_role = account_role(user) if user else None
        rol = attrs.get("rol", previous_role)
        if user and user.pk == self.context["request"].user.pk:
            if rol != "administrador":
                raise serializers.ValidationError({"rol": "Debes conservar tu rol de administrador."})
            if attrs.get("is_active") is False:
                raise serializers.ValidationError({"is_active": "No puedes desactivar tu propia cuenta."})

        perfil = getattr(user, "perfil_sucursal", None)
        previous_branch = perfil.sucursal if perfil else None
        sucursal = attrs.get("sucursal", previous_branch)
        if rol == "vendedor" and not (sucursal and sucursal.activa):
            # Legacy sellers must still be revocable when their branch is missing or inactive.
            revoking = (
                previous_role == "vendedor" and attrs.get("is_active") is False
                and sucursal == previous_branch
            )
            if not revoking:
                raise serializers.ValidationError({"sucursal": "Selecciona una sucursal activa."})

        if "password" in attrs:
            candidate = User(**{
                field: attrs.get(field, getattr(user, field, ""))
                for field in ("username", "first_name", "last_name", "email")
            })
            try:
                validate_password(attrs["password"], candidate)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({"password": exc.messages}) from exc

        attrs["rol"] = rol
        attrs["sucursal"] = sucursal if rol == "vendedor" else None
        return attrs

    def create(self, validated_data):
        return self._save_account(User(), validated_data)

    def update(self, instance, validated_data):
        return self._save_account(instance, validated_data)

    def _save_account(self, user, validated_data):
        rol = validated_data.pop("rol")
        sucursal = validated_data.pop("sucursal")
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(user, field, value)
        if password is not None:
            user.set_password(password)

        try:
            with transaction.atomic():
                user.save()
                if not user.is_superuser:
                    self._save_role(user, rol, sucursal)
        except IntegrityError as exc:
            if User.objects.filter(username=user.username).exclude(pk=user.pk).exists():
                raise serializers.ValidationError({"username": "Este nombre de usuario ya está en uso."}) from exc
            raise
        return user

    def _save_role(self, user, rol, sucursal):
        group = Group.objects.get(name=ROLE_GROUPS[rol])
        other_groups = user.groups.filter(name__in=ROLE_GROUPS.values()).exclude(pk=group.pk)
        user.groups.remove(*other_groups)
        user.groups.add(group)

        if sucursal is None:
            PerfilSucursal.objects.filter(user=user).delete()
            user.perfil_sucursal = None
        else:
            perfil, _ = PerfilSucursal.objects.update_or_create(
                user=user, defaults={"sucursal": sucursal},
            )
            user.perfil_sucursal = perfil


class CuentaViewMixin:
    permission_classes = (IsCommerceAdmin,)
    serializer_class = CuentaSerializer

    def get_queryset(self):
        staff = User.objects.filter(groups__name__in=ROLE_GROUPS.values())
        queryset = (
            User.objects.filter(Q(is_superuser=True) | Q(pk__in=staff.values("pk")))
            .select_related("perfil_sucursal__sucursal")
            .prefetch_related("groups")
            .order_by("username", "pk")
        )
        if self.request.method == "PATCH":
            queryset = queryset.select_for_update(of=("self",))
        return queryset


class CuentasView(CuentaViewMixin, generics.ListCreateAPIView):
    pass


class CuentaDetailView(CuentaViewMixin, generics.RetrieveUpdateAPIView):
    http_method_names = ("get", "patch", "head", "options")

    def get_object(self):
        user = super().get_object()
        if self.request.method == "PATCH" and user.is_superuser and user.pk != self.request.user.pk:
            raise PermissionDenied("Solo el superusuario puede editar su propia cuenta.")
        return user

    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)
