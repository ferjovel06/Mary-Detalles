from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase

from commerce.models.branches import PerfilSucursal, Sucursal


User = get_user_model()
PASSWORD = "Cascada-pebble-493?"


class CuentasAPITests(APITestCase):
    url = "/api/comercio/gestion/cuentas/"

    def setUp(self):
        self.admin = self.make_user("gerencia", "Administrador")
        self.seller = self.make_user("vendedora", "Vendedor")
        self.crm_only = self.make_user("soporte")
        self.branch = Sucursal.objects.create(
            nombre="Centro", slug="centro", direccion="Managua", horario="9 a 5", telefono="22222222",
        )
        self.inactive_branch = Sucursal.objects.create(
            nombre="Cerrada", slug="cerrada", direccion="Managua", horario="9 a 5",
            telefono="22222223", activa=False,
        )

    def make_user(self, username, group=None):
        user = User.objects.create_user(username=username, password=PASSWORD)
        if group:
            user.groups.add(Group.objects.get(name=group))
        return user

    def detail(self, user):
        return f"{self.url}{user.pk}/"

    def test_anonymous_and_seller_cannot_access_accounts(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        PerfilSucursal.objects.create(user=self.seller, sucursal=self.branch)
        self.client.force_authenticate(user=self.seller)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.get(self.detail(self.seller)).status_code, 403)
        self.assertEqual(self.client.post(self.url, {}, format="json").status_code, 403)
        self.assertEqual(self.client.patch(self.detail(self.seller), {}, format="json").status_code, 403)

    def test_admin_lists_staff_and_can_create_a_seller(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual({data["id"] for data in response.data}, {self.admin.pk, self.seller.pk})
        self.assertEqual(self.client.get(self.detail(self.crm_only)).status_code, 404)
        response = self.client.post(self.url, {
            "username": "mercado", "first_name": "Andrea", "last_name": "Mercado",
            "email": "andrea@example.test", "rol": "vendedor", "sucursal": self.branch.pk,
            "password": PASSWORD,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data, {
            "id": response.data["id"], "username": "mercado", "first_name": "Andrea",
            "last_name": "Mercado", "email": "andrea@example.test", "rol": "vendedor",
            "sucursal": self.branch.pk, "is_active": True,
        })
        user = User.objects.get(pk=response.data["id"])
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(user.perfil_sucursal.sucursal, self.branch)
        login = APIClient().post("/api/auth/token/", {
            "username": user.username, "password": PASSWORD,
        }, format="json")
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.data["usuario"]["rol"], "vendedor")

    def test_invalid_seller_payload_does_not_create_an_account(self):
        self.client.force_authenticate(user=self.admin)
        payload = {"username": "cuenta_nueva", "rol": "vendedor", "sucursal": self.branch.pk}
        for fields, error in (
            ({}, "password"),
            ({"password": "12345678"}, "password"),
            ({"password": PASSWORD, "sucursal": self.inactive_branch.pk}, "sucursal"),
            ({"password": PASSWORD, "sucursal": None}, "sucursal"),
        ):
            with self.subTest(fields=fields):
                response = self.client.post(self.url, {**payload, **fields}, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn(error, response.data)
                self.assertFalse(User.objects.filter(username=payload["username"]).exists())

    def test_role_change_replaces_group_and_branch_but_preserves_other_groups(self):
        PerfilSucursal.objects.create(user=self.seller, sucursal=self.branch)
        unrelated_group = Group.objects.create(name="Reportes")
        self.seller.groups.add(unrelated_group)
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(self.detail(self.seller), {"rol": "administrador"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIsNone(response.data["sucursal"])
        self.assertFalse(PerfilSucursal.objects.filter(user=self.seller).exists())
        self.assertEqual(set(self.seller.groups.values_list("name", flat=True)), {"Administrador", "Reportes"})
        response = self.client.patch(self.detail(self.seller), {
            "rol": "vendedor", "sucursal": self.branch.pk,
        }, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["sucursal"], self.branch.pk)
        self.assertEqual(set(self.seller.groups.values_list("name", flat=True)), {"Vendedor", "Reportes"})

    def test_revoked_legacy_seller_loses_existing_token_and_cannot_log_in(self):
        seller_client = APIClient()
        credentials = {"username": self.seller.username, "password": PASSWORD}
        token = seller_client.post("/api/auth/token/", credentials, format="json").data["access"]
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(self.detail(self.seller), {"is_active": False}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertFalse(response.data["is_active"])
        seller_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(seller_client.get("/api/leads/").status_code, 401)
        self.assertEqual(seller_client.post("/api/auth/token/", credentials, format="json").status_code, 401)
        self.assertEqual(
            self.client.patch(self.detail(self.seller), {"is_active": True}, format="json").status_code,
            400,
        )

    def test_administrator_cannot_lock_their_account_or_edit_a_superuser(self):
        superuser = User.objects.create_superuser(username="raiz", password=PASSWORD)
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.client.get(self.detail(superuser)).data["rol"], "administrador")
        self.assertEqual(
            self.client.patch(self.detail(superuser), {"first_name": "Cambio"}, format="json").status_code, 403,
        )
        for payload in ({"rol": "vendedor", "sucursal": self.branch.pk}, {"is_active": False}):
            with self.subTest(payload=payload):
                result = self.client.patch(self.detail(self.admin), payload, format="json")
                self.assertEqual(result.status_code, 400, result.data)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
        self.assertTrue(self.admin.groups.filter(name="Administrador").exists())
