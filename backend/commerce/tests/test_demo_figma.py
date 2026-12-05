from io import StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from rest_framework.test import APITestCase

from commerce.management.commands.cargar_demo_figma import ASSETS, demo_photo_url
from commerce.models import Categoria, Producto, Promocion, Sucursal


class FigmaDemoTests(APITestCase):
    def test_loads_catalog_and_reference_photos_without_overwriting_existing_data(self):
        branch = Sucursal.objects.create(
            slug="chinandega", nombre="Sucursal existente", telefono="98765432", horario="06:00 AM - 05:00 PM",
        )
        category = Categoria.objects.create(nombre="Regalos")
        basket = Producto.objects.create(
            nombre="Cesta de regalo", sucursal=branch, categoria=category,
            descripcion="Descripción editada", ocasion="Cumpleaños", precio_orientativo=900,
        )
        custom_photo = "https://example.com/rosa.jpg"
        roses = Producto.objects.create(
            nombre="Arreglo de rosas personalizado", sucursal=branch, categoria=category,
            descripcion="Arreglo existente", ocasion="Aniversario", fotos=[custom_photo],
        )
        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            masaya = Sucursal.objects.create(slug="masaya", nombre="Masaya")
            previous_bear_photo = demo_photo_url("peluche.png")
            bear = Producto.objects.create(
                nombre="Peluche mediano", sucursal=masaya, categoria=category,
                descripcion="Peluche existente", ocasion="Cumpleaños", fotos=[previous_bear_photo, custom_photo],
            )
            call_command("cargar_demo_figma", stdout=StringIO())
            basket.refresh_from_db()
            reference_photos = basket.fotos
            self.assertEqual(len(reference_photos), 1)
            call_command("cargar_demo_figma", stdout=StringIO())

            self.assertEqual(Sucursal.objects.count(), 2)
            self.assertEqual(Categoria.objects.count(), 6)
            self.assertEqual(Producto.objects.count(), 8)
            self.assertEqual(Promocion.objects.count(), 3)
            branch.refresh_from_db()
            self.assertEqual(branch.nombre, "Sucursal existente")
            self.assertEqual(branch.telefono, "+505 9876 5432")
            self.assertEqual(branch.direccion, "Paseo de las Flores, local 12")
            self.assertEqual(branch.horario, "06:00–17:00")
            masaya = Sucursal.objects.get(slug="masaya")
            self.assertEqual(masaya.telefono, "+505 0000 0000")
            self.assertEqual(masaya.horario, "Lunes a sábado · 09:00–18:00")
            basket.refresh_from_db()
            roses.refresh_from_db()
            bear.refresh_from_db()
            self.assertEqual(basket.descripcion, "Descripción editada")
            self.assertEqual(basket.precio_orientativo, 900)
            self.assertEqual(basket.fotos, reference_photos)
            self.assertEqual(roses.fotos, [custom_photo])
            self.assertNotEqual(bear.fotos[0], previous_bear_photo)
            self.assertEqual(bear.fotos[1:], [custom_photo])
            for product in Producto.objects.exclude(pk=roses.pk):
                self.assertTrue(product.fotos, product.nombre)
                image_response = self.client.get(product.fotos[0])
                image_response.close()
                self.assertEqual(image_response.status_code, 200, product.nombre)
            response = self.client.get(branch.foto_url)
            response.close()
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "image/jpeg")
            self.assertTrue(self.client.get("/api/comercio/promociones/").data[0]["demostrativa"])

    def test_admin_can_upload_a_branch_photo_without_contact_details(self):
        user = get_user_model().objects.create_user(username="gestor")
        user.groups.add(Group.objects.get(name="Administrador"))
        self.client.force_authenticate(user)
        photo = SimpleUploadedFile("masaya.png", (ASSETS / "masaya.png").read_bytes(), content_type="image/png")
        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            response = self.client.post("/api/comercio/gestion/sucursales/", {
                "nombre": "Masaya", "foto": photo, "activa": "true",
            }, format="multipart")
            self.assertEqual(response.status_code, 201, response.data)
            self.assertTrue(response.data["activa"])
            self.assertEqual(response.data["telefono"], "")
            photo_response = self.client.get(response.data["foto_url"])
            photo_response.close()
            self.assertEqual(photo_response.status_code, 200)
