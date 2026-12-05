from django.contrib import admin

from commerce.models.branches import PerfilSucursal, Sucursal
from commerce.models.contact import MensajeContacto


@admin.register(Sucursal)
class SucursalAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug", "activa")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(PerfilSucursal)
class PerfilSucursalAdmin(admin.ModelAdmin):
    list_display = ("user", "sucursal")
    list_filter = ("sucursal",)
    autocomplete_fields = ("user",)


@admin.register(MensajeContacto)
class MensajeContactoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "correo", "creado_en")
    search_fields = ("nombre", "correo")
    readonly_fields = ("nombre", "correo", "mensaje", "creado_en")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
