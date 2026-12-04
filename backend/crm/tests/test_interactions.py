from datetime import datetime, timedelta, timezone

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase

from crm.models.interactions import Interaccion
from crm.models.leads import Lead


class LeadInteractionsTests(APITestCase):
    def setUp(self):
        users = get_user_model().objects
        self.vendedor = users.create_user(username="vendedor")
        self.otro_vendedor = users.create_user(username="otro_vendedor")
        grupo = Group.objects.get(name="Vendedor")
        grupo.user_set.add(self.vendedor, self.otro_vendedor)
        self.lead = self.create_lead(self.vendedor)
        self.otro_lead = self.create_lead(self.otro_vendedor)
        self.url = f"/api/leads/{self.lead.pk}/interacciones/"
        self.fecha = datetime(2026, 8, 1, 12, tzinfo=timezone.utc)
        self.payload = {
            "tipo": "llamada", "nota": "Se envio una cotizacion", "fecha": self.fecha.isoformat(),
        }

    def create_lead(self, vendedor):
        return Lead.objects.create(
            nombre="Andrea", correo="andrea@example.test", telefono="80000001",
            interes="Taza con nombre", fuente=Lead.Fuente.INSTAGRAM, asignado_a=vendedor,
        )

    def test_requires_authentication(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertEqual(self.client.post(self.url, self.payload, format="json").status_code, 401)

    def test_seller_can_read_but_cannot_add_notes_to_unassigned_lead(self):
        self.client.force_authenticate(self.vendedor)
        lead = self.create_lead(None)
        url = f"/api/leads/{lead.pk}/interacciones/"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, self.payload, format="json").status_code, 403)

    def test_manual_interaction_cannot_impersonate_status_history(self):
        self.client.force_authenticate(self.vendedor)
        result = self.client.post(
            self.url, {**self.payload, "tipo": Interaccion.Tipo.CAMBIO_ESTADO}, format="json",
        )
        self.assertEqual(result.status_code, 400)
        self.assertIn("tipo", result.data)

    def test_requires_crm_role(self):
        user = get_user_model().objects.create_user(username="sin_rol")
        self.client.force_authenticate(user=user)

        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, self.payload, format="json").status_code, 403)
        self.assertFalse(Interaccion.objects.exists())

    def test_lists_only_parent_interactions_newest_first(self):
        self.client.force_authenticate(user=self.vendedor)
        self.assertEqual(self.client.get(self.url).data, [])

        values = {"tipo": Interaccion.Tipo.LLAMADA, "nota": "Seguimiento"}
        anterior = self.lead.interacciones.create(fecha=self.fecha - timedelta(hours=1), **values)
        misma_fecha = self.lead.interacciones.create(fecha=self.fecha, **values)
        reciente = self.lead.interacciones.create(
            fecha=self.fecha, registrada_por=self.vendedor, **values,
        )
        self.otro_lead.interacciones.create(fecha=self.fecha, **values)

        result = self.client.get(self.url)

        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            [item["id"] for item in result.data], [reciente.pk, misma_fecha.pk, anterior.pk],
        )
        self.assertEqual(
            [item["registrada_por"] for item in result.data], [self.vendedor.username, None, None],
        )

    def test_sets_parent_and_author_on_server(self):
        self.client.force_authenticate(user=self.vendedor)
        payload = {
            **self.payload, "lead": self.otro_lead.pk, "registrada_por": self.otro_vendedor.username,
        }

        result = self.client.post(self.url, payload, format="json")

        self.assertEqual(result.status_code, 201)
        interaccion = Interaccion.objects.get()
        self.assertEqual(interaccion.fecha, self.fecha)
        self.assertEqual(interaccion.registrada_por, self.vendedor)
        response_data = {**result.data, "fecha": datetime.fromisoformat(result.data["fecha"])}
        self.assertEqual(response_data, {
            "id": interaccion.pk, "lead": self.lead.pk, "tipo": self.payload["tipo"],
            "nota": self.payload["nota"], "fecha": self.fecha,
            "registrada_por": self.vendedor.username,
        })

    def test_invalid_fields_return_bad_request_for_visible_lead(self):
        self.client.force_authenticate(user=self.vendedor)

        result = self.client.post(self.url, {"tipo": "sms", "fecha": "ayer"}, format="json")

        self.assertEqual(result.status_code, 400)
        self.assertEqual(set(result.data), {"tipo", "nota", "fecha"})
        self.assertFalse(Interaccion.objects.exists())

    def test_missing_and_out_of_scope_parent_return_not_found(self):
        self.client.force_authenticate(user=self.vendedor)

        for pk in (self.otro_lead.pk, self.otro_lead.pk + 100):
            with self.subTest(pk=pk):
                url = f"/api/leads/{pk}/interacciones/"
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, {}, format="json").status_code, 404)

        self.assertFalse(Interaccion.objects.exists())
