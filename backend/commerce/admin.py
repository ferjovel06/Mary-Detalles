from django.contrib import admin

from commerce.models.branches import PerfilSucursal, Sucursal


@admin.register(Sucursal)
class SucursalAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug", "activa")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(PerfilSucursal)
class PerfilSucursalAdmin(admin.ModelAdmin):
    list_display = ("user", "sucursal")
    list_filter = ("sucursal",)
    autocomplete_fields = ("user",)
