from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase

from commerce.models.branches import PerfilSucursal, Sucursal


class BranchManagementTests(APITestCase):
    url = "/api/comercio/gestion/sucursales/"
    public_url = "/api/comercio/sucursales/"
    branch_data = {
        "nombre": "León Centro",
        "direccion": "Centro de León",
        "horario": "8:00 a 17:00",
        "telefono": "+505 8888 0000",
    }

    @classmethod
    def setUpTestData(cls):
        users = get_user_model()
        cls.admin = users.objects.create_user(username="gestion_sucursales")
        cls.admin.groups.add(Group.objects.get(name="Administrador"))
        cls.seller = users.objects.create_user(username="ventas_sucursal")
        cls.seller.groups.add(Group.objects.get(name="Vendedor"))
        cls.branch = Sucursal.objects.create(slug="masaya", **{**cls.branch_data, "nombre": "Masaya"})
        PerfilSucursal.objects.create(user=cls.seller, sucursal=cls.branch)

    def test_admin_can_register_edit_and_deactivate_a_branch(self):
        self.client.force_authenticate(self.admin)
        created = self.client.post(self.url, self.branch_data, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["slug"], "leon-centro")
        self.assertTrue(created.data["activa"])
        branch_id = created.data["id"]
        self.assertIn(branch_id, [item["id"] for item in self.client.get(self.public_url).data])

        detail_url = f"{self.url}{branch_id}/"
        edited = self.client.patch(detail_url, {"nombre": "León", "activa": False}, format="json")
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.data["nombre"], "León")
        self.assertEqual(edited.data["slug"], "leon-centro")
        self.assertFalse(self.client.get(detail_url).data["activa"])
        self.assertIn(branch_id, [item["id"] for item in self.client.get(self.url).data])
        self.assertNotIn(branch_id, [item["id"] for item in self.client.get(self.public_url).data])

    def test_non_admins_cannot_manage_branches(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.client.force_authenticate(self.seller)
        self.assertEqual(self.client.post(self.url, self.branch_data, format="json").status_code, 403)
        url = f"{self.url}{self.branch.pk}/"
        self.assertEqual(self.client.patch(url, {"activa": False}, format="json").status_code, 403)

    def test_rejects_invalid_map_url_and_duplicate_slug(self):
        self.client.force_authenticate(self.admin)
        invalid = self.client.post(self.url, {**self.branch_data, "mapa_url": "no-es-url"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("mapa_url", invalid.data)
        duplicate = self.client.post(self.url, {**self.branch_data, "nombre": "Másaya"}, format="json")
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn("nombre", duplicate.data)
