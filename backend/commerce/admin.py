from django.contrib import admin

from commerce.models.branches import HorarioSucursal, PerfilSucursal, Sucursal
from commerce.models.contact import MensajeContacto


class HorarioSucursalInline(admin.TabularInline):
    model = HorarioSucursal
    extra = 0
    max_num = 7


@admin.register(Sucursal)
class SucursalAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug", "activa")
    inlines = (HorarioSucursalInline,)
    readonly_fields = ("horario",)
    prepopulated_fields = {"slug": ("nombre",)}

    def save_formset(self, request, form, formset, change):
        super().save_formset(request, form, formset, change)
        if formset.has_changed() and form.instance.horario:
            form.instance.horario = ""
            form.instance.save(update_fields=["horario"])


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
