from django.core.files.storage import default_storage
from django.db import IntegrityError, transaction
from django.utils.text import slugify
from rest_framework import serializers

from commerce.models.branches import HorarioSucursal, Sucursal
from commerce.services.branches import format_weekly_hours, normalize_branch_phone, normalize_hours
from commerce.services.images import PHOTO_URL_PREFIX, store_catalog_photo, validate_uploaded_photo


class ScheduleDaySerializer(serializers.Serializer):
    dia = serializers.ChoiceField(choices=HorarioSucursal.Dia.choices)
    apertura = serializers.TimeField(format="%H:%M", input_formats=["%H:%M"])
    cierre = serializers.TimeField(format="%H:%M", input_formats=["%H:%M"])

    def validate(self, attrs):
        if attrs["cierre"] <= attrs["apertura"]:
            raise serializers.ValidationError("El cierre debe ser posterior a la apertura.")
        return attrs


class WeeklyScheduleField(serializers.JSONField):
    def to_internal_value(self, data):
        items = super().to_internal_value(data)
        days = ScheduleDaySerializer(data=items, many=True, max_length=7)
        days.is_valid(raise_exception=True)
        if len({day["dia"] for day in days.validated_data}) != len(days.validated_data):
            raise serializers.ValidationError("Ingresá un solo horario por día.")
        return days.validated_data

    def to_representation(self, value):
        return ScheduleDaySerializer(value.all(), many=True).data


class SucursalPublicaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sucursal
        fields = ("id", "slug", "nombre", "direccion", "horario", "telefono", "mapa_url", "foto_url")

    def to_representation(self, instance):
        result = super().to_representation(instance)
        if summary := format_weekly_hours(instance.horarios.all()):
            result["horario"] = summary
        return result


class AdminBranchSerializer(SucursalPublicaSerializer):
    horarios = WeeklyScheduleField(required=False)
    foto = serializers.FileField(required=False, write_only=True)

    class Meta:
        model = Sucursal
        fields = (*SucursalPublicaSerializer.Meta.fields, "activa", "foto", "horarios")
        read_only_fields = ("slug",)

    def validate_horario(self, value):
        return normalize_hours(value)

    def validate_telefono(self, value):
        return normalize_branch_phone(value)

    def save_with_photo(self, save, validated_data):
        photo = validated_data.pop("foto", None)
        if photo is None:
            return save(validated_data)
        filename = store_catalog_photo(photo, validate_uploaded_photo(photo))
        validated_data["foto_url"] = f"{PHOTO_URL_PREFIX}{filename.rsplit('/', 1)[-1]}/"
        try:
            return save(validated_data)
        except Exception:
            default_storage.delete(filename)
            raise

    def create(self, validated_data):
        slug = slugify(validated_data["nombre"])
        if not slug:
            raise serializers.ValidationError({"nombre": "Ingresá un nombre que incluya letras o números."})
        try:
            with transaction.atomic():
                return self.save_with_photo(self.create_branch, {**validated_data, "slug": slug})
        except IntegrityError:
            if Sucursal.objects.filter(slug=slug).exists():
                raise serializers.ValidationError({"nombre": "Ya existe una sucursal con ese identificador."})
            raise

    def create_branch(self, data):
        hours = data.pop("horarios", None)
        if hours is not None:
            data["horario"] = ""
        branch = super().create(data)
        if hours:
            HorarioSucursal.objects.bulk_create([HorarioSucursal(sucursal=branch, **day) for day in hours])
        return branch

    @transaction.atomic
    def update(self, instance, validated_data):
        branch = Sucursal.objects.select_for_update().get(pk=instance.pk)
        return self.save_with_photo(lambda data: self.update_branch(branch, data), validated_data)

    def update_branch(self, branch, data):
        hours = data.pop("horarios", None)
        if hours is not None:
            data["horario"] = ""
        elif "horario" in data:
            current = format_weekly_hours(branch.horarios.all())
            if current:
                if data["horario"] == current:
                    data.pop("horario")
                else:
                    hours = []

        branch = super().update(branch, data)
        if hours is not None:
            branch.horarios.all().delete()
            HorarioSucursal.objects.bulk_create([HorarioSucursal(sucursal=branch, **day) for day in hours])
        return branch
