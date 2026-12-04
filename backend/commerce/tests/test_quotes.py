from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from crm.models.leads import Lead

from commerce.models.branches import PerfilSucursal, Sucursal
from commerce.models.catalog import Producto
from commerce.models.categories import Categoria
from commerce.models.quotes import ObservacionSolicitud, SolicitudCotizacion


class QuoteAPITests(APITestCase):
    public_url = "/api/comercio/cotizaciones/"
    management_url = "/api/comercio/gestion/cotizaciones/"

    @classmethod
    def setUpTestData(cls):
        cls.branch = Sucursal.objects.create(
            slug="centro", nombre="Centro", direccion="Managua",
            horario="9 a 17", telefono="80000001",
        )
        cls.other_branch = Sucursal.objects.create(
            slug="oriental", nombre="Oriental", direccion="Managua",
            horario="9 a 17", telefono="80000002",
        )
        cls.product = Producto.objects.create(
            sucursal=cls.branch, nombre="Taza personalizada", descripcion="Cerámica",
            categoria=Categoria.objects.create(nombre="tazas"), ocasion="cumpleanos",
        )
        cls.other_product = Producto.objects.create(
            sucursal=cls.other_branch, nombre="Caja sorpresa", descripcion="Regalo",
            categoria=Categoria.objects.create(nombre="cajas"), ocasion="cumpleanos",
        )
        cls.seller = get_user_model().objects.create_user(username="vendedor_centro")
        cls.seller.groups.add(Group.objects.get(name="Vendedor"))
        PerfilSucursal.objects.create(user=cls.seller, sucursal=cls.branch)
        cls.admin = get_user_model().objects.create_user(username="administrador")
        cls.admin.groups.add(Group.objects.get(name="Administrador"))

        cls.quote = SolicitudCotizacion.objects.create(
            nombre="Andrea", telefono="80000001", sucursal=cls.branch, producto=cls.product,
        )
        cls.other_quote = SolicitudCotizacion.objects.create(
            nombre="Lucía", telefono="80000003", sucursal=cls.other_branch,
            producto=cls.other_product,
        )

    def setUp(self):
        self.payload = {
            "nombre": "María", "telefono": "+505 80000007", "sucursal": self.branch.pk,
            "producto": self.product.pk, "detalles": "Una taza con nombre",
        }

    def quote_url(self, quote):
        return f"{self.management_url}{quote.pk}/"

    def test_public_request_creates_separate_quote_and_returns_only_acknowledgement(self):
        response = self.client.post(
            self.public_url, {**self.payload, "estado": "finalizada"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        quote = SolicitudCotizacion.objects.get(pk=response.data["id"])
        self.assertEqual(response.data, {"id": quote.pk, "estado": "pendiente"})
        self.assertEqual(quote.telefono, self.payload["telefono"])
        self.assertEqual(quote.detalles, self.payload["detalles"])
        self.assertEqual(quote.producto, self.product)
        self.assertEqual(quote.sucursal, self.branch)
        self.assertFalse(Lead.objects.exists())
        self.assertEqual(self.client.get(self.public_url).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.get(self.quote_url(quote)).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_public_request_requires_customer_name_and_phone(self):
        response = self.client.post(
            self.public_url, {**self.payload, "nombre": " ", "telefono": ""}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("nombre", response.data)
        self.assertIn("telefono", response.data)

    def test_public_request_validates_phone_format_and_requires_details(self):
        response = self.client.post(
            self.public_url, {**self.payload, "telefono": "llamar 80000007", "detalles": " "},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.data), {"telefono", "detalles"})
        self.assertEqual(SolicitudCotizacion.objects.count(), 2)

    def test_public_request_rejects_product_from_another_branch(self):
        response = self.client.post(
            self.public_url, {**self.payload, "producto": self.other_product.pk}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("producto", response.data)
        self.assertEqual(SolicitudCotizacion.objects.count(), 2)

    def test_public_request_rejects_inactive_product_and_inactive_branch(self):
        Producto.objects.filter(pk=self.product.pk).update(activo=False)
        response = self.client.post(self.public_url, self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("producto", response.data)

        Producto.objects.filter(pk=self.product.pk).update(activo=True)
        Sucursal.objects.filter(pk=self.branch.pk).update(activa=False)
        response = self.client.post(self.public_url, self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("sucursal", response.data)
        self.assertEqual(SolicitudCotizacion.objects.count(), 2)

    def test_staff_lists_are_scoped_to_seller_branch_or_all_for_admin(self):
        self.client.force_authenticate(self.seller)
        response = self.client.get(self.management_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([quote["id"] for quote in response.data], [self.quote.pk])

        self.client.force_authenticate(self.admin)
        response = self.client.get(self.management_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([quote["id"] for quote in response.data], [self.other_quote.pk, self.quote.pk])
        filtered = self.client.get(self.management_url, {"sucursal": self.other_branch.pk})
        self.assertEqual([quote["id"] for quote in filtered.data], [self.other_quote.pk])

        self.client.force_authenticate(self.seller)
        excluded = self.client.get(self.management_url, {"sucursal": self.other_branch.pk})
        self.assertEqual(excluded.data, [])

    def test_branch_seller_can_update_state_and_add_attributed_observation(self):
        self.client.force_authenticate(self.seller)
        url = self.quote_url(self.quote)
        response = self.client.patch(
            url, {"estado": "en_atencion", "sucursal": self.other_branch.pk}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["estado"], "en_atencion")
        self.assertEqual(response.data["sucursal"], self.branch.pk)

        response = self.client.patch(url, {"estado": "otro"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            f"{url}observaciones/", {"nota": "Se llamó al cliente", "usuario": self.admin.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["usuario"], self.seller.pk)
        self.assertTrue(response.data["fecha"])
        self.assertEqual(self.client.get(f"{url}observaciones/").data, [response.data])
        self.assertEqual(ObservacionSolicitud.objects.get().solicitud, self.quote)

    def test_seller_cannot_read_or_edit_quote_or_observations_from_another_branch(self):
        self.client.force_authenticate(self.seller)
        url = self.quote_url(self.other_quote)
        note_url = f"{url}observaciones/"

        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.patch(url, {"estado": "finalizada"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(self.client.get(note_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.post(note_url, {"nota": "Fuera de la sucursal"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertFalse(ObservacionSolicitud.objects.exists())
