from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase

from crm.models.leads import Lead


class Week4Cases(APITestCase):
    def setUp(self):
        group = Group.objects.get(name="Vendedor")
        self.user = get_user_model().objects.create_user(
            username="vendedor_prueba", password="solo-prueba-local",
        )
        self.user.groups.add(group)
        self.payload = {
            "nombre": "Andrea Prueba", "correo": "andrea@example.test",
            "telefono": "80000001", "interes": "Taza con nombre", "fuente": "instagram",
        }

    def login(self, password="solo-prueba-local"):
        return self.client.post(
            "/api/auth/token/", {"username": self.user.username, "password": password},
            format="json",
        )

    def authenticate(self):
        token = self.login().data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_cp01_login(self):
        result = self.login()
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.data["access"])
        self.assertEqual(result.data["usuario"]["rol"], "vendedor")

    def test_cp02_wrong_password(self):
        self.assertEqual(self.login("incorrecta").status_code, 401)

    def test_cp03_list_without_token(self):
        self.assertEqual(self.client.get("/api/leads/").status_code, 401)

    def test_cp04_valid_lead(self):
        self.authenticate()
        result = self.client.post("/api/leads/", self.payload, format="json")
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.data["estado"], "nuevo")
        self.assertEqual(Lead.objects.get(pk=result.data["id"]).asignado_a, self.user)

    def test_cp05_missing_email(self):
        self.authenticate()
        del self.payload["correo"]
        result = self.client.post("/api/leads/", self.payload, format="json")
        self.assertEqual(result.status_code, 400)
        self.assertIn("correo", result.data)

    def test_cp06_filter_status(self):
        self.authenticate()
        Lead.objects.create(**self.payload, asignado_a=self.user)
        Lead.objects.create(**self.payload, estado=Lead.Estado.COTIZADO, asignado_a=self.user)
        result = self.client.get("/api/leads/?estado=cotizado")
        self.assertEqual(result.status_code, 200)
        self.assertEqual([item["estado"] for item in result.data], ["cotizado"])

    def test_detail_update_and_health(self):
        self.assertEqual(self.client.get("/api/health/").data, {"status": "ok"})
        self.authenticate()
        lead = Lead.objects.create(**self.payload, estado=Lead.Estado.COTIZADO, asignado_a=self.user)
        url = f"/api/leads/{lead.pk}/"
        self.assertEqual(self.client.get(url).status_code, 200)
        result = self.client.put(url, {**self.payload, "interes": "Caja sorpresa"}, format="json")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["estado"], "cotizado")
        self.assertEqual(result.data["interes"], "Caja sorpresa")
        self.assertEqual(result.data["asignado_a"], self.user.username)
        self.assertEqual(self.client.get("/api/leads/999999/").status_code, 404)


class LeadPermissionCases(APITestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        seller_group = Group.objects.get(name="Vendedor")
        admin_group = Group.objects.get(name="Administrador")
        cls.seller = users.create_user(username="vendedora")
        cls.other_seller = users.create_user(username="otro_vendedor")
        cls.inactive_seller = users.create_user(username="inactivo", is_active=False)
        cls.admin = users.create_user(username="administradora")
        cls.superuser = users.create_user(username="superuser", is_superuser=True)
        cls.unprivileged_user = users.create_user(username="sin_rol", is_staff=True)
        seller_group.user_set.add(cls.seller, cls.other_seller, cls.inactive_seller, cls.admin)
        admin_group.user_set.add(cls.admin)

        cls.payload = {
            "nombre": "Andrea Prueba", "correo": "andrea@example.test",
            "telefono": "80000001", "interes": "Taza con nombre", "fuente": "instagram",
        }
        cls.own = Lead.objects.create(**cls.payload, asignado_a=cls.seller)
        cls.other = Lead.objects.create(**cls.payload, asignado_a=cls.other_seller)
        cls.unassigned = Lead.objects.create(**cls.payload)

    def test_seller_sees_own_and_unassigned_leads_even_with_filters(self):
        self.client.force_authenticate(self.seller)
        result = self.client.get("/api/leads/?q=Andrea&fuente=instagram&estado=nuevo")
        self.assertEqual(result.status_code, 200)
        self.assertCountEqual([item["id"] for item in result.data], [self.own.pk, self.unassigned.pk])

        other_url = f"/api/leads/{self.other.pk}/"
        self.assertEqual(self.client.get(other_url).status_code, 404)
        self.assertEqual(self.client.put(other_url, self.payload, format="json").status_code, 404)
        unassigned_url = f"/api/leads/{self.unassigned.pk}/"
        self.assertEqual(self.client.get(unassigned_url).status_code, 200)
        self.assertEqual(self.client.put(unassigned_url, self.payload, format="json").status_code, 200)
        self.unassigned.refresh_from_db()
        self.assertIsNone(self.unassigned.asignado_a_id)

    def test_seller_cannot_assign_another_user_or_unassign(self):
        self.client.force_authenticate(self.seller)
        for assignee in (self.other_seller.username, None):
            with self.subTest(assignee=assignee):
                payload = {**self.payload, "asignado_a": assignee}
                created = self.client.post("/api/leads/", payload, format="json")
                updated = self.client.put(f"/api/leads/{self.own.pk}/", payload, format="json")
                self.assertEqual(created.status_code, 403)
                self.assertEqual(updated.status_code, 403)

        claim = self.client.put(
            f"/api/leads/{self.unassigned.pk}/",
            {**self.payload, "asignado_a": self.seller.username}, format="json",
        )
        self.assertEqual(claim.status_code, 403)

        self.own.refresh_from_db()
        self.assertEqual(self.own.asignado_a, self.seller)
        self.assertEqual(Lead.objects.count(), 3)

    def test_seller_can_explicitly_assign_self(self):
        self.client.force_authenticate(self.seller)
        result = self.client.post(
            "/api/leads/", {**self.payload, "asignado_a": self.seller.username}, format="json",
        )
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.data["asignado_a"], self.seller.username)

    def test_admin_and_superuser_see_all_leads(self):
        for user in (self.admin, self.superuser):
            with self.subTest(user=user.username):
                self.client.force_authenticate(user)
                result = self.client.get("/api/leads/")
                self.assertEqual(result.status_code, 200)
                self.assertCountEqual(
                    [item["id"] for item in result.data],
                    [self.own.pk, self.other.pk, self.unassigned.pk],
                )
                self.assertEqual(self.client.get(f"/api/leads/{self.unassigned.pk}/").status_code, 200)

    def test_admin_can_assign_active_seller_and_clear_assignment(self):
        self.client.force_authenticate(self.admin)
        created = self.client.post("/api/leads/", self.payload, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertIsNone(created.data["asignado_a"])

        url = f"/api/leads/{self.own.pk}/"
        for assignee in (self.other_seller.username, None):
            with self.subTest(assignee=assignee):
                result = self.client.put(url, {**self.payload, "asignado_a": assignee}, format="json")
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.data["asignado_a"], assignee)

    def test_admin_assignment_requires_an_active_seller(self):
        self.client.force_authenticate(self.admin)
        for assignee in (self.inactive_seller, self.admin, self.superuser, self.unprivileged_user):
            with self.subTest(assignee=assignee.username):
                payload = {**self.payload, "asignado_a": assignee.username}
                result = self.client.post("/api/leads/", payload, format="json")
                self.assertEqual(result.status_code, 400)
                self.assertIn("asignado_a", result.data)

    def test_staff_without_crm_role_is_forbidden(self):
        self.client.force_authenticate(self.unprivileged_user)
        self.assertEqual(self.client.get("/api/leads/").status_code, 403)
        self.assertEqual(self.client.post("/api/leads/", self.payload, format="json").status_code, 403)
        url = f"/api/leads/{self.own.pk}/"
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.put(url, self.payload, format="json").status_code, 403)
