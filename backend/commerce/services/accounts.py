from django.contrib.auth import get_user_model


User = get_user_model()


ROLE_GROUPS = {"administrador": "Administrador", "vendedor": "Vendedor"}


def account_role(user):
    group_names = {group.name for group in user.groups.all()}
    if user.is_superuser or ROLE_GROUPS["administrador"] in group_names:
        return "administrador"
    return "vendedor"
