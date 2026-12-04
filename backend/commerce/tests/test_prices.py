from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from commerce.models.branches import Sucursal
from commerce.models.catalog import Producto
from commerce.models.categories import Categoria
from commerce.models.prices import CambioCatalogo, SolicitudPrecio
from commerce.services.prices import propose_price


class PriceApprovalTests(APITestCase):
    precios_url = "/api/comercio/gestion/precios/"
    historial_url = "/api/comercio/gestion/historial/"

    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(username="ana_admin")
        self.admin.groups.add(Group.objects.get_or_create(name="Administrador")[0])
        self.seller = user_model.objects.create_user(username="luis_vendedor")
        self.seller.groups.add(Group.objects.get_or_create(name="Vendedor")[0])
        branch = Sucursal.objects.create(
            slug="centro", nombre="Centro", direccion="Managua", horario="8 a 17 h", telefono="88888888",
        )
        self.product = Producto.objects.create(
            sucursal=branch, nombre="Caja de regalo", descripcion="Con moño",
            categoria=Categoria.objects.create(nombre="Cajas"), ocasion="Cumpleaños", precio_orientativo=Decimal("120.00"),
        )

    def resolve(self, proposal, decision):
        return self.client.post(
            f"{self.precios_url}{proposal.pk}/resolver/", {"decision": decision}, format="json",
        )

    def test_approve_price_on_request_and_record_publication(self):
        proposal = propose_price(self.product, None, self.seller)
        self.client.force_authenticate(self.admin)

        pending = self.client.get(f"{self.precios_url}?estado=pendiente")
        self.assertEqual(pending.status_code, status.HTTP_200_OK)
        self.assertEqual(pending.data[0]["precio_anterior"], "120.00")
        self.assertIsNone(pending.data[0]["precio_propuesto"])
        self.assertEqual(pending.data[0]["solicitado_por"], self.seller.username)
        self.assertIsNone(pending.data[0]["resuelto_por"])

        response = self.resolve(proposal, "aprobar")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["estado"], SolicitudPrecio.Estado.APROBADA)
        self.assertEqual(response.data["resuelto_por"], self.admin.username)
        self.assertIsNotNone(response.data["resuelto_en"])

        self.product.refresh_from_db()
        self.assertIsNone(self.product.precio_orientativo)
        self.assertEqual(self.client.get(f"{self.precios_url}?estado=pendiente").data, [])
        self.assertEqual(self.resolve(proposal, "aprobar").status_code, status.HTTP_409_CONFLICT)

        history = self.client.get(self.historial_url)
        self.assertEqual(history.status_code, status.HTTP_200_OK)
        self.assertEqual(len(history.data), 1)
        event = history.data[0]
        self.assertEqual(event["accion"], CambioCatalogo.PRECIO_PUBLICADO)
        self.assertEqual(event["usuario"], self.admin.username)
        self.assertEqual(event["producto"], self.product.pk)
        self.assertEqual(event["detalles"], {"solicitud": proposal.pk, "precio_anterior": "120.00", "precio_nuevo": None})

    def test_stale_proposal_can_be_rejected_after_published_price_changes_and_returns(self):
        proposal = propose_price(self.product, Decimal("150.00"), self.seller)
        self.client.force_authenticate(self.admin)
        product_url = f"/api/comercio/gestion/productos/{self.product.pk}/"
        for price in ("140.00", "120.00"):
            response = self.client.patch(product_url, {"precio_orientativo": price}, format="json")
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(self.resolve(proposal, "aprobar").status_code, status.HTTP_409_CONFLICT)
        proposal.refresh_from_db()
        self.assertEqual(proposal.estado, SolicitudPrecio.Estado.PENDIENTE)
        response = self.resolve(proposal, "rechazar")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["estado"], SolicitudPrecio.Estado.RECHAZADA)
        self.product.refresh_from_db()
        self.assertEqual(self.product.precio_orientativo, Decimal("120.00"))
        self.assertEqual(CambioCatalogo.objects.filter(accion=CambioCatalogo.PRECIO_PUBLICADO).count(), 2)

    def test_approving_one_request_makes_other_request_for_same_original_price_stale(self):
        first = propose_price(self.product, Decimal("150.00"), self.seller)
        second = propose_price(self.product, Decimal("160.00"), self.seller)
        self.client.force_authenticate(self.admin)

        self.assertEqual(self.resolve(first, "aprobar").status_code, status.HTTP_200_OK)
        self.assertEqual(self.resolve(second, "aprobar").status_code, status.HTTP_409_CONFLICT)
        self.product.refresh_from_db()
        self.assertEqual(self.product.precio_orientativo, Decimal("150.00"))

    def test_seller_cannot_read_approvals_or_history_or_resolve(self):
        proposal = propose_price(self.product, Decimal("150.00"), self.seller)
        self.client.force_authenticate(self.seller)

        self.assertEqual(self.client.get(self.precios_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(self.historial_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.resolve(proposal, "aprobar").status_code, status.HTTP_403_FORBIDDEN)

    def test_unknown_decision_does_not_resolve_request(self):
        proposal = propose_price(self.product, Decimal("150.00"), self.seller)
        self.client.force_authenticate(self.admin)

        self.assertEqual(self.resolve(proposal, "publicar").status_code, status.HTTP_400_BAD_REQUEST)
        proposal.refresh_from_db()
        self.assertEqual(proposal.estado, SolicitudPrecio.Estado.PENDIENTE)
