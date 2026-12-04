from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase

from crm.models.leads import Lead


class MetricsTests(APITestCase):
    url = "/api/metricas/"

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.administrator = users.create_user(username="admin_metricas")
        cls.administrator.groups.add(Group.objects.get(name="Administrador"))
        cls.seller = users.create_user(username="vendedor_metricas")
        cls.seller.groups.add(Group.objects.get(name="Vendedor"))

    def test_requires_authentication(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_authenticated_user_without_crm_role_cannot_see_metrics(self):
        user = get_user_model().objects.create_user(username="sin_rol_metricas")
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_seller_without_assigned_leads_gets_empty_metrics(self):
        self.client.force_authenticate(self.seller)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 0)

    def test_empty_metrics_include_every_status_and_source(self):
        self.client.force_authenticate(self.administrator)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "total": 0,
            "por_estado": dict.fromkeys(Lead.Estado.values, 0),
            "por_fuente": dict.fromkeys(Lead.Fuente.values, 0),
            "tasa_conversion": 0,
        })

    def test_metrics_count_all_leads_and_round_conversion(self):
        lead = {
            "nombre": "Pedido de prueba",
            "correo": "pedido@example.test",
            "telefono": "80000001",
            "interes": "Taza con nombre",
        }
        Lead.objects.create(
            **lead, estado=Lead.Estado.GANADO, fuente=Lead.Fuente.INSTAGRAM,
            asignado_a=self.seller,
        )
        Lead.objects.create(**lead, estado=Lead.Estado.NUEVO, fuente=Lead.Fuente.INSTAGRAM)
        Lead.objects.create(**lead, estado=Lead.Estado.NUEVO, fuente=Lead.Fuente.WEB)

        self.client.force_authenticate(self.administrator)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "total": 3,
            "por_estado": {**dict.fromkeys(Lead.Estado.values, 0), "ganado": 1, "nuevo": 2},
            "por_fuente": {**dict.fromkeys(Lead.Fuente.values, 0), "instagram": 2, "web": 1},
            "tasa_conversion": 33.33,
        })
        self.client.force_authenticate(self.seller)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["tasa_conversion"], 100)
