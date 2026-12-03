from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import QuerySet
from rest_framework.test import APITestCase

from .models import Lead


class LeadStatusTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.seller = get_user_model().objects.create_user(username="vendedora_pipeline")
        cls.other_seller = get_user_model().objects.create_user(username="vendedor_pipeline")
        Group.objects.get(name="Vendedor").user_set.add(cls.seller, cls.other_seller)

    def setUp(self):
        self.client.force_authenticate(user=self.seller)

    def create_lead(self, **overrides):
        data = {
            "nombre": "Camila Prueba",
            "correo": "camila@example.test",
            "telefono": "80000001",
            "interes": "Caja personalizada",
            "fuente": Lead.Fuente.INSTAGRAM,
            "asignado_a": self.seller,
        }
        return Lead.objects.create(**(data | overrides))

    def change_status(self, lead, estado):
        return self.client.patch(f"/api/leads/{lead.pk}/estado/", {"estado": estado}, format="json")

    def test_progresses_through_either_terminal_state(self):
        for terminal in (Lead.Estado.GANADO, Lead.Estado.PERDIDO):
            with self.subTest(terminal=terminal):
                lead = self.create_lead()
                for estado in (Lead.Estado.CONTACTADO, Lead.Estado.COTIZADO, terminal):
                    result = self.change_status(lead, estado)
                    self.assertEqual(result.status_code, 200)
                    self.assertEqual(result.data["estado"], estado)
                    self.assertEqual(result.data["id"], lead.pk)
                    self.assertEqual(result.data["asignado_a"], self.seller.username)
                lead.refresh_from_db()
                self.assertEqual(lead.estado, terminal)
                other_terminal = Lead.Estado.PERDIDO if terminal == Lead.Estado.GANADO else Lead.Estado.GANADO
                self.assertEqual(self.change_status(lead, other_terminal).status_code, 400)

    def test_rejects_unknown_states_skips_and_reversals(self):
        lead = self.create_lead(estado=Lead.Estado.CONTACTADO)
        for estado in ("en_espera", Lead.Estado.GANADO, Lead.Estado.NUEVO):
            with self.subTest(estado=estado):
                result = self.change_status(lead, estado)
                self.assertEqual(result.status_code, 400)
                self.assertIn("estado", result.data)
        empty = self.client.patch(f"/api/leads/{lead.pk}/estado/", {}, format="json")
        self.assertEqual(empty.status_code, 400)
        self.assertIn("estado", empty.data)
        lead.refresh_from_db()
        self.assertEqual(lead.estado, Lead.Estado.CONTACTADO)

    def test_repeating_current_state_preserves_timestamp(self):
        lead = self.create_lead(estado=Lead.Estado.GANADO)
        timestamp = lead.actualizado_en
        result = self.change_status(lead, Lead.Estado.GANADO)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["estado"], Lead.Estado.GANADO)
        lead.refresh_from_db()
        self.assertEqual(lead.actualizado_en, timestamp)

    def test_missing_and_out_of_scope_leads_return_404(self):
        other_lead = self.create_lead(asignado_a=self.other_seller)
        self.assertEqual(self.change_status(other_lead, Lead.Estado.CONTACTADO).status_code, 404)
        self.assertEqual(self.change_status(Lead(pk=999999), Lead.Estado.CONTACTADO).status_code, 404)

    def test_requires_a_crm_role(self):
        lead = self.create_lead()
        self.client.force_authenticate(user=None)
        self.assertEqual(self.change_status(lead, Lead.Estado.CONTACTADO).status_code, 401)
        account = get_user_model().objects.create_user(username="sin_rol_pipeline")
        self.client.force_authenticate(user=account)
        self.assertEqual(self.change_status(lead, Lead.Estado.CONTACTADO).status_code, 403)

    def test_competing_terminal_change_is_preserved(self):
        lead = self.create_lead(estado=Lead.Estado.COTIZADO)
        update = QuerySet.update

        def update_after_competing_change(queryset, **values):
            update(Lead.objects.filter(pk=lead.pk), estado=Lead.Estado.PERDIDO)
            return update(queryset, **values)

        with patch.object(QuerySet, "update", update_after_competing_change):
            result = self.change_status(lead, Lead.Estado.GANADO)

        self.assertEqual(result.status_code, 400)
        self.assertIn("estado", result.data)
        lead.refresh_from_db()
        self.assertEqual(lead.estado, Lead.Estado.PERDIDO)
