from decimal import Decimal
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zlib import compress, crc32

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from commerce.models.branches import PerfilSucursal, Sucursal
from commerce.models.catalog import Producto
from commerce.models.categories import Categoria
from commerce.models.prices import CambioCatalogo, SolicitudPrecio


PUBLIC_PRODUCTS = "/api/comercio/productos/"
STAFF_PRODUCTS = "/api/comercio/gestion/productos/"


def image_chunk(kind, contents):
    return (
        len(contents).to_bytes(4, "big") + kind + contents
        + crc32(kind + contents).to_bytes(4, "big")
    )


PNG = (
    b"\x89PNG\r\n\x1a\n"
    + image_chunk(b"IHDR", b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x00\x00\x00\x00")
    + image_chunk(b"IDAT", compress(b"\x00\x80"))
    + image_chunk(b"IEND", b"")
)


class CatalogTests(APITestCase):
    def setUp(self):
        self.branch = self.create_branch("centro")
        self.other_branch = self.create_branch("norte")
        self.closed_branch = self.create_branch("sur", activa=False)
        users = get_user_model().objects
        self.seller = users.create_user(username="catalogo_vendedor")
        self.admin = users.create_user(username="catalogo_administrador")
        self.seller.groups.add(Group.objects.get_or_create(name="Vendedor")[0])
        self.admin.groups.add(Group.objects.get_or_create(name="Administrador")[0])
        PerfilSucursal.objects.create(user=self.seller, sucursal=self.branch)
        self.data = {
            "nombre": "Taza con nombre",
            "descripcion": "Cerámica personalizada",
            "categoria": "Tazas",
            "ocasion": "Cumpleaños",
            "fotos": ["https://example.com/taza.jpg"],
            "precio_orientativo": "25.00",
            "personalizacion": "Nombre y color",
            "destacado": True,
        }
        tazas = Categoria.objects.create(nombre="Tazas")
        cajas = Categoria.objects.create(nombre="Cajas")
        model_fields = {**self.data, "categoria": tazas}
        self.product = Producto.objects.create(sucursal=self.branch, **model_fields)
        self.other_product = Producto.objects.create(
            sucursal=self.other_branch,
            **{**self.data, "nombre": "Caja de cumpleaños", "categoria": cajas, "destacado": False},
        )
        self.inactive_product = Producto.objects.create(sucursal=self.branch, activo=False, **model_fields)
        self.closed_branch_product = Producto.objects.create(sucursal=self.closed_branch, **model_fields)

    @staticmethod
    def create_branch(slug, activa=True):
        return Sucursal.objects.create(
            slug=slug, nombre=slug.title(), direccion="Avenida principal",
            horario="9:00 a 18:00", telefono="8888-8888", activa=activa,
        )

    def test_public_catalog_returns_only_products_from_active_branches(self):
        result = self.client.get(PUBLIC_PRODUCTS)
        self.assertEqual(result.status_code, status.HTTP_200_OK)
        self.assertCountEqual(
            [entry["id"] for entry in result.data], [self.product.pk, self.other_product.pk],
        )
        result = self.client.get(f"{PUBLIC_PRODUCTS}{self.product.pk}/")
        self.assertEqual(result.data, {
            "id": self.product.pk, **self.data, "activo": True,
            "sucursal": {
                "id": self.branch.pk, "slug": self.branch.slug, "nombre": self.branch.nombre,
                "direccion": self.branch.direccion, "horario": self.branch.horario,
                "telefono": self.branch.telefono, "mapa_url": self.branch.mapa_url,
                "foto_url": self.branch.foto_url,
            },
        })
        for product in (self.inactive_product, self.closed_branch_product):
            with self.subTest(product=product.pk):
                result = self.client.get(f"{PUBLIC_PRODUCTS}{product.pk}/")
                self.assertEqual(result.status_code, status.HTTP_404_NOT_FOUND)

    def test_public_catalog_filters(self):
        for params, expected in (
            ({"q": "cerámica", "categoria": "tazas", "ocasion": "cumpleaños"}, [self.product.pk]),
            ({"q": "caja", "sucursal": "norte", "destacado": "false"}, [self.other_product.pk]),
            ({"destacado": "true"}, [self.product.pk]),
            ({"sucursal": "sur"}, []),
            ({"q": "Tazas"}, []),
        ):
            with self.subTest(params=params):
                result = self.client.get(PUBLIC_PRODUCTS, params)
                self.assertEqual(result.status_code, status.HTTP_200_OK)
                self.assertEqual([entry["id"] for entry in result.data], expected)
        self.assertEqual(
            self.client.get(PUBLIC_PRODUCTS, {"destacado": "perhaps"}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_seller_can_create_and_disable_only_in_assigned_branch(self):
        self.assertEqual(self.client.get(STAFF_PRODUCTS).status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.seller)
        result = self.client.get(STAFF_PRODUCTS)
        self.assertCountEqual([entry["id"] for entry in result.data], [self.product.pk, self.inactive_product.pk])
        foreign_url = f"{STAFF_PRODUCTS}{self.other_product.pk}/"
        self.assertEqual(self.client.get(foreign_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.patch(foreign_url, {"activo": False}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        result = self.client.post(STAFF_PRODUCTS, {**self.data, "sucursal": self.other_branch.pk}, format="json")
        self.assertEqual(result.status_code, status.HTTP_403_FORBIDDEN)
        result = self.client.post(STAFF_PRODUCTS, self.data, format="json")
        self.assertEqual(result.status_code, status.HTTP_201_CREATED)
        self.assertEqual(result.data["sucursal"]["id"], self.branch.pk)
        self.assertEqual(result.data["precio_orientativo"], "25.00")
        product_id = result.data["id"]
        own_url = f"{STAFF_PRODUCTS}{product_id}/"
        result = self.client.patch(own_url, {"sucursal": self.other_branch.pk}, format="json")
        self.assertEqual(result.status_code, status.HTTP_403_FORBIDDEN)
        result = self.client.patch(own_url, {"activo": False}, format="json")
        self.assertEqual(result.status_code, status.HTTP_200_OK)
        self.assertFalse(result.data["activo"])
        self.assertEqual(self.client.get(f"{PUBLIC_PRODUCTS}{product_id}/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(own_url).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertFalse(Producto.objects.get(pk=product_id).activo)
        self.assertCountEqual(
            CambioCatalogo.objects.filter(producto_id=product_id, usuario=self.seller).values_list(
                "accion", flat=True,
            ),
            ["creado", "desactivado"],
        )

    def test_admin_must_select_active_branch_and_product_inputs_are_validated(self):
        self.client.force_authenticate(self.admin)
        for fields, error in (
            ({}, "sucursal"),
            ({"sucursal": self.closed_branch.pk}, "sucursal"),
            ({"sucursal": self.branch.pk, "fotos": "https://example.com/taza.jpg"}, "fotos"),
            ({"sucursal": self.branch.pk, "fotos": ["ftp://example.com/taza.jpg"]}, "fotos"),
            ({"sucursal": self.branch.pk, "fotos": [17]}, "fotos"),
            ({"sucursal": self.branch.pk, "precio_orientativo": "-0.01"}, "precio_orientativo"),
        ):
            with self.subTest(fields=fields):
                result = self.client.post(STAFF_PRODUCTS, {**self.data, **fields}, format="json")
                self.assertEqual(result.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(error, result.data)
        result = self.client.post(STAFF_PRODUCTS, {**self.data, "sucursal": self.other_branch.pk}, format="json")
        self.assertEqual(result.status_code, status.HTTP_201_CREATED)
        self.assertEqual(result.data["sucursal"]["id"], self.other_branch.pk)

    def test_seller_price_proposal_preserves_published_price_and_applies_other_edits(self):
        url = f"{STAFF_PRODUCTS}{self.product.pk}/"
        self.client.force_authenticate(self.seller)
        result = self.client.patch(url, {"precio_orientativo": "30.00", "nombre": "Taza nueva"}, format="json")
        self.assertEqual(result.status_code, status.HTTP_200_OK)
        self.assertEqual(result.data["precio_orientativo"], "25.00")
        self.product.refresh_from_db()
        self.assertEqual(self.product.precio_orientativo, Decimal("25.00"))
        self.assertEqual(self.product.nombre, "Taza nueva")
        proposal = SolicitudPrecio.objects.get(producto=self.product)
        self.assertEqual(proposal.precio_anterior, Decimal("25.00"))
        self.assertEqual(proposal.precio_propuesto, Decimal("30.00"))
        self.assertEqual(proposal.solicitado_por, self.seller)
        self.assertEqual(proposal.estado, SolicitudPrecio.Estado.PENDIENTE)

    def test_admin_can_publish_price_and_move_product(self):
        url = f"{STAFF_PRODUCTS}{self.product.pk}/"
        self.client.force_authenticate(self.admin)
        result = self.client.patch(
            url, {"precio_orientativo": "30.00", "sucursal": self.other_branch.pk}, format="json",
        )
        self.assertEqual(result.status_code, status.HTTP_200_OK)
        self.assertEqual(result.data["precio_orientativo"], "30.00")
        self.assertEqual(result.data["sucursal"]["id"], self.other_branch.pk)
        self.product.refresh_from_db()
        self.assertEqual(self.product.precio_orientativo, Decimal("30.00"))
        self.assertEqual(self.product.sucursal, self.other_branch)
        change = CambioCatalogo.objects.get(producto=self.product, usuario=self.admin, accion="precio_publicado")
        self.assertEqual(change.detalles, {"precio_anterior": "25.00", "precio_nuevo": "30.00"})

    def test_attachments_store_a_safe_url_visible_in_product_and_audit(self):
        with TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
            self.client.force_authenticate(self.seller)
            url = f"{STAFF_PRODUCTS}{self.product.pk}/fotos/"
            upload = SimpleUploadedFile("regalo.png", PNG, "image/png")
            result = self.client.post(url, {"foto": upload}, format="multipart")
            self.assertEqual(result.status_code, status.HTTP_200_OK)
            photo_url = result.data["fotos"][-1]
            self.assertRegex(photo_url, r"^/api/comercio/fotos/[a-f0-9]{32}\.png/$")
            self.assertEqual(
                self.client.patch(
                    f"{STAFF_PRODUCTS}{self.product.pk}/", {"fotos": result.data["fotos"]},
                    format="json",
                ).status_code, status.HTTP_200_OK,
            )
            self.client.force_authenticate(None)
            result = self.client.get(photo_url)
            self.assertEqual(result.status_code, status.HTTP_200_OK)
            self.assertEqual(result["Content-Type"], "image/png")
            self.assertEqual(result["X-Content-Type-Options"], "nosniff")
            self.assertEqual(b"".join(result.streaming_content), PNG)
            self.assertEqual(
                self.client.get("/api/comercio/fotos/regalo.png/").status_code,
                status.HTTP_404_NOT_FOUND,
            )
            self.assertTrue(CambioCatalogo.objects.filter(
                producto=self.product, usuario=self.seller, accion="editado",
                detalles={"campos": ["fotos"]},
            ).exists())

    def test_attachments_reject_unsafe_images_and_cross_branch_writes(self):
        self.client.force_authenticate(self.seller)
        own = f"{STAFF_PRODUCTS}{self.product.pk}/fotos/"
        foreign = f"{STAFF_PRODUCTS}{self.other_product.pk}/fotos/"
        for name, data in (
            ("regalo.exe", PNG),
            ("regalo.png", b"<html>not an image</html>"),
            ("regalo.svg", b"<svg />"),
            ("regalo.png", PNG[:-2]),
        ):
            with self.subTest(filename=name):
                result = self.client.post(
                    own, {"foto": SimpleUploadedFile(name, data, "image/png")}, format="multipart",
                )
                self.assertEqual(result.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("foto", result.data)
        with patch("commerce.services.images.MAX_PHOTO_SIZE", 20):
            result = self.client.post(
                own, {"foto": SimpleUploadedFile("regalo.png", PNG, "image/png")},
                format="multipart",
            )
            self.assertEqual(result.status_code, status.HTTP_400_BAD_REQUEST)
        result = self.client.post(
            foreign, {"foto": SimpleUploadedFile("regalo.png", PNG, "image/png")},
            format="multipart",
        )
        self.assertEqual(result.status_code, status.HTTP_404_NOT_FOUND)
