from datetime import date, time
from hashlib import sha256
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from commerce.models import Categoria, HorarioSucursal, Producto, Promocion, Sucursal
from commerce.services.branches import normalize_branch_phone, normalize_hours
from commerce.services.images import PHOTO_URL_PREFIX, validate_uploaded_photo


ASSETS = Path(__file__).resolve().parents[2] / "demo_assets"
BRANCHES = {"chinandega": "Chinandega", "masaya": "Masaya"}
BRANCH_DEMO_CONTACTS = {
    "chinandega": {
        "direccion": "Paseo de las Flores, local 12",
        "horario": "Lunes a sábado · 08:00–17:00",
        "telefono": "+505 0000 0000",
    },
    "masaya": {
        "direccion": "Avenida de los Regalos, local 08",
        "horario": "Lunes a sábado · 09:00–18:00",
        "telefono": "+505 0000 0000",
    },
}
PREVIOUS_DEMO_CONTACTS = {
    "chinandega": {
        "direccion": "Paseo de las Flores, local 12 (ficticia)",
        "horario": "Lunes a sábado, 8:00 a. m. a 5:00 p. m. (ejemplo)",
    },
    "masaya": {
        "direccion": "Avenida de los Regalos, local 08 (ficticia)",
        "horario": "Lunes a sábado, 9:00 a. m. a 6:00 p. m. (ejemplo)",
    },
}
CATEGORIES = (
    "Regalos", "Peluches", "Papelería", "Arreglos personalizados",
    "Accesorios", "Ocasiones especiales",
)
PROMOTIONS = (
    ("Peluches seleccionados", "10% de descuento en peluches seleccionados.",
     "Ejemplo de 10% de descuento en peluches. Selección y condiciones por definir.", 30),
    ("Arreglos especiales", "Lleva dos arreglos seleccionados por el precio de uno.",
     "Ejemplo de beneficio en dos arreglos. Selección y condiciones por definir.", 15),
    ("Personalizados con amor", "15% de descuento en artículos personalizados seleccionados.",
     "Ejemplo de 15% en artículos personalizados. Selección y condiciones por definir.", 31),
)
RESTORED_PHOTOS = {
    "peluche.png": "peluche-hd.jpg",
    "caja.png": "caja-hd.jpg",
    "taza.png": "taza-hd.jpg",
    "rosas-detalle.png": "rosas-detalle-hd.jpg",
    "cesta.jpg": "cesta-hd.jpg",
    "cuaderno.jpg": "cuaderno-hd.jpg",
    "globo.jpg": "globo-hd.jpg",
    "cuidado.jpg": "cuidado-hd.jpg",
}
PRODUCTS = (
    {
        "nombre": "Arreglo de rosas personalizado", "sucursal": "chinandega",
        "categoria": "Regalos", "ocasion": "Aniversario", "precio_orientativo": 850,
        "descripcion": "Un arreglo para sorprender en una ocasión especial. Personaliza el color, "
        "el empaque y el mensaje para convertirlo en un detalle único.",
        "personalizacion": "Rosas rojas, rosa o marfil. Empaque y mensaje para tarjeta.",
        "destacado": True, "fotos": ("rosas.png", "rosas-detalle.png"),
    },
    {
        "nombre": "Peluche mediano", "sucursal": "masaya",
        "categoria": "Peluches", "ocasion": "Cumpleaños", "precio_orientativo": 450,
        "descripcion": "Peluche mediano de oso con lazo morado.",
        "destacado": True, "fotos": ("peluche.png",),
    },
    {
        "nombre": "Caja de regalo sorpresa", "sucursal": "chinandega",
        "categoria": "Regalos", "ocasion": "Cumpleaños", "precio_orientativo": 650,
        "descripcion": "Caja de regalo con chocolates y un lazo decorativo.",
        "destacado": True, "fotos": ("caja.png",),
    },
    {
        "nombre": "Taza personalizada", "sucursal": "masaya",
        "categoria": "Accesorios", "ocasion": "Día de la Madre", "precio_orientativo": 250,
        "descripcion": "Taza rosa con corazones y mensaje para mamá.",
        "personalizacion": "Mensaje o nombre personalizado.",
        "destacado": True, "fotos": ("taza.png",),
    },
    {
        "nombre": "Cesta de regalo", "sucursal": "chinandega",
        "categoria": "Arreglos personalizados", "ocasion": "Ocasiones especiales", "precio_orientativo": 750,
        "descripcion": "Cesta con dulces y una taza de regalo.",
        "fotos": ("cesta.jpg",),
    },
    {
        "nombre": "Cuaderno personalizado", "sucursal": "masaya",
        "categoria": "Papelería", "ocasion": "Graduación", "precio_orientativo": 280,
        "descripcion": "Cuaderno de espiral con portada decorada.",
        "personalizacion": "Texto en la portada.",
        "fotos": ("cuaderno.jpg",),
    },
    {
        "nombre": "Globo personalizado", "sucursal": "chinandega",
        "categoria": "Ocasiones especiales", "ocasion": "Cumpleaños", "precio_orientativo": 180,
        "descripcion": "Globo rosa de corazón con mensaje de cumpleaños.",
        "personalizacion": "Mensaje personalizado.",
        "fotos": ("globo.jpg",),
    },
    {
        "nombre": "Set de cuidado personal", "sucursal": "masaya",
        "categoria": "Regalos", "ocasion": "Ocasiones especiales", "precio_orientativo": 620,
        "descripcion": "Productos y accesorios de cuidado personal en un empaque de regalo.",
        "fotos": ("cuidado.jpg",),
    },
)


def demo_photo_url(name, *, store=True):
    content = (ASSETS / name).read_bytes()
    photo = ContentFile(content, name=name)
    extension = validate_uploaded_photo(photo)
    filename = f"{sha256(content).hexdigest()[:32]}.{extension}"
    path = f"catalogo/{filename}"
    if store and not default_storage.exists(path):
        stored = default_storage.save(path, photo)
        if stored != path:
            default_storage.delete(stored)
    return f"{PHOTO_URL_PREFIX}{filename}/"


class Command(BaseCommand):
    help = "Carga el catálogo de ejemplo de Figma y conserva los registros existentes."

    @transaction.atomic
    def handle(self, *args, **options):
        counts = {"sucursales": 0, "categorías": 0, "productos": 0, "promociones": 0}
        branches = {}
        for slug, name in BRANCHES.items():
            branch, created = Sucursal.objects.get_or_create(slug=slug, defaults={"nombre": name})
            pending = {}
            for field, value in BRANCH_DEMO_CONTACTS[slug].items():
                current = getattr(branch, field)
                if not current or current == PREVIOUS_DEMO_CONTACTS[slug].get(field):
                    normalized = value
                elif field == "horario":
                    normalized = normalize_hours(current)
                elif field == "telefono":
                    normalized = normalize_branch_phone(current)
                else:
                    normalized = current
                if current != normalized:
                    pending[field] = normalized
            if branch.nombre == f"Mary Detalles {name}":
                pending["nombre"] = name
            if not branch.foto_url or branch.foto_url == demo_photo_url(f"{slug}.png", store=False):
                pending["foto_url"] = demo_photo_url(f"{slug}-hd.jpg")
            for field, value in pending.items():
                setattr(branch, field, value)
            if pending:
                branch.save(update_fields=list(pending))
            if created:
                opening, closing = BRANCH_DEMO_CONTACTS[slug]["horario"].split(" · ")[1].split("–")
                HorarioSucursal.objects.bulk_create([
                    HorarioSucursal(sucursal=branch, dia=day, apertura=time.fromisoformat(opening),
                                    cierre=time.fromisoformat(closing))
                    for day in range(6)
                ])
            branches[slug] = branch
            counts["sucursales"] += created

        categories = {}
        for name in CATEGORIES:
            category, created = Categoria.objects.get_or_create(nombre__iexact=name, defaults={"nombre": name})
            categories[name] = category
            counts["categorías"] += created

        with_added_photos = 0
        for product in PRODUCTS:
            fields = product.copy()
            name = fields.pop("nombre")
            branch = branches[fields.pop("sucursal")]
            fields["categoria"] = categories[fields["categoria"]]
            existing = Producto.objects.filter(nombre__iexact=name, sucursal=branch).first()
            source_photos = fields["fotos"]
            if existing and existing.fotos:
                restored_urls = {
                    demo_photo_url(source, store=False): RESTORED_PHOTOS[source]
                    for source in source_photos if source in RESTORED_PHOTOS
                }
                photos = [
                    demo_photo_url(restored_urls[url]) if url in restored_urls else url
                    for url in existing.fotos
                ]
                if photos != existing.fotos:
                    with_added_photos += Producto.objects.filter(pk=existing.pk, fotos=existing.fotos).update(
                        fotos=photos, actualizado_en=timezone.now(),
                    )
                continue
            fields["fotos"] = [demo_photo_url(RESTORED_PHOTOS.get(photo, photo)) for photo in source_photos]
            if existing is None:
                Producto.objects.create(nombre=name, sucursal=branch, **fields)
                counts["productos"] += 1
            else:
                with_added_photos += Producto.objects.filter(pk=existing.pk, fotos=[]).update(
                    fotos=fields["fotos"], actualizado_en=timezone.now(),
                )

        for title, description, previous_description, end_day in PROMOTIONS:
            promotion, created = Promocion.objects.get_or_create(titulo=title, defaults={
                "descripcion": description, "inicio": date(2026, 12, 1),
                "fin": date(2026, 12, end_day), "demostrativa": True,
            })
            if promotion.demostrativa and promotion.descripcion == previous_description:
                promotion.descripcion = description
                promotion.save(update_fields=["descripcion"])
            counts["promociones"] += created

        self.stdout.write(self.style.SUCCESS(
            "Registros nuevos: " + ", ".join(f"{count} {kind}" for kind, count in counts.items()) + ".",
        ))
        if with_added_photos:
            self.stdout.write(self.style.SUCCESS(f"Productos existentes con fotos agregadas o restauradas: {with_added_photos}."))
