from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase

from commerce.models.branches import Sucursal
from commerce.models.catalog import Producto
from commerce.models.categories import Categoria
from commerce.models.customers import PerfilCliente
from commerce.models.quotes import SolicitudCotizacion


class CustomerFlowTests(APITestCase):
    registration = "/api/comercio/clientes/registro/"
    login = "/api/comercio/clientes/sesion/"
    profile = "/api/comercio/clientes/perfil/"
    history = "/api/comercio/clientes/cotizaciones/"
    quote = "/api/comercio/cotizaciones/"
    password = "Local-QA!x792"

    @classmethod
    def setUpTestData(cls):
        cls.branch = Sucursal.objects.create(
            slug="prueba", nombre="Prueba", direccion="Dirección de prueba",
            horario="9 a 17", telefono="80000000",
        )
        cls.product = Producto.objects.create(
            sucursal=cls.branch, nombre="Taza QA", descripcion="De prueba", ocasion="Otro",
            categoria=Categoria.objects.create(nombre="Tazas"),
        )

    def register(self, email):
        result = self.client.post(self.registration, {
            "nombre": "Cliente QA", "correo": email, "password": self.password,
        }, format="json")
        self.assertEqual(result.status_code, 201, result.data)
        return result.data

    def customer(self, email):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.register(email)['access']}")
        return client

    def test_customer_registration_and_login_never_grant_staff_access(self):
        profile = self.register("PERSONA@example.test")["cliente"]
        self.assertEqual(profile["correo"], "persona@example.test")
        user = PerfilCliente.objects.get(correo=profile["correo"]).usuario
        self.assertTrue(user.check_password(self.password))
        self.assertFalse(user.is_staff or user.groups.exists())
        result = self.client.post(self.registration, {
            "nombre": "Duplicado", "correo": profile["correo"], "password": self.password,
        }, format="json")
        self.assertEqual(result.status_code, 400)
        body = {"correo": "PERSONA@example.test", "password": self.password}
        self.assertEqual(self.client.post(self.login, {**body, "password": "incorrecta"}, format="json").status_code, 401)
        result = self.client.post(self.login, body, format="json")
        self.assertEqual(result.status_code, 200, result.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {result.data['access']}")
        self.assertEqual(self.client.get("/api/leads/").status_code, 401)
        self.assertEqual(self.client.get("/api/comercio/gestion/cotizaciones/").status_code, 401)
        self.assertEqual(self.client.get(self.profile).status_code, 200)
        user.is_active = False
        user.save(update_fields=["is_active"])
        self.assertEqual(self.client.get(self.profile).status_code, 401)

    def test_quote_history_only_includes_authenticated_customers_own_submissions(self):
        alice = self.customer("alice@example.test")
        bruno = self.customer("bruno@example.test")
        payload = {
            "nombre": "Cliente ficticio", "telefono": "80000000", "sucursal": self.branch.pk,
            "producto": self.product.pk, "detalles": "Prueba",
            "cliente": PerfilCliente.objects.get(correo="bruno@example.test").pk,
        }
        self.assertEqual(self.client.get(self.history).status_code, 401)
        guest = self.client.post(self.quote, payload, format="json")
        owned = alice.post(self.quote, payload, format="json")
        self.assertEqual((guest.status_code, owned.status_code), (201, 201))
        self.assertIsNone(SolicitudCotizacion.objects.get(pk=guest.data["id"]).cliente_id)
        history = alice.get(self.history).data
        self.assertEqual([row["id"] for row in history], [owned.data["id"]])
        self.assertNotIn("observaciones", history[0])
        self.assertEqual(bruno.get(self.history).data, [])
        result = alice.patch(self.profile, {"nombre": "Nuevo", "telefono": "80000004"}, format="json")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(alice.get(self.profile).data["nombre"], "Nuevo")
        self.assertEqual(alice.patch(self.profile, {"telefono": "inválido"}, format="json").status_code, 400)
        admin = get_user_model().objects.create_superuser(username="staff_qa", password=self.password)
        jwt = self.client.post("/api/auth/token/", {"username": admin.username, "password": self.password}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt.data['access']}")
        self.assertEqual(self.client.get(self.history).status_code, 401)
