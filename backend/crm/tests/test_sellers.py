from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase


class SellerOptionsTests(APITestCase):
    url = "/api/vendedores/"

    def test_only_administrators_can_list_assignable_sellers(self):
        users = get_user_model().objects
        sellers = Group.objects.get(name="Vendedor")
        admins = Group.objects.get(name="Administrador")
        seller = users.create_user(username="zelia")
        seller.groups.add(sellers)
        users.create_user(username="ana").groups.add(sellers)
        users.create_user(username="inactivo", is_active=False).groups.add(sellers)
        users.create_user(username="cliente")
        admin = users.create_user(username="admin")
        admin.groups.add(admins, sellers)
        superuser = users.create_user(username="super", is_superuser=True)
        superuser.groups.add(sellers)

        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.client.force_authenticate(seller)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        for user in (admin, superuser):
            self.client.force_authenticate(user)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), ["ana", "zelia"])
