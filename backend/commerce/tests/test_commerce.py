from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase

from crm.models.leads import Lead

from commerce.models.branches import PerfilSucursal, Sucursal
from commerce.models.catalog import Producto
from commerce.models.categories import Categoria


class CommerceFlowsTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        Categoria.objects.create(nombre="Regalos")
        cls.sucursal = Sucursal.objects.create(
            slug="chinandega", nombre="Chinandega", direccion="Dirección de prueba",
            horario="8:00 a 17:00", telefono="+505 8000 0001",
        )
        cls.otra = Sucursal.objects.create(
            slug="masaya", nombre="Masaya", direccion="Otra dirección de prueba",
            horario="9:00 a 16:00", telefono="+505 8000 0002",
        )
        cls.inactiva = Sucursal.objects.create(
            slug="cerrada", nombre="Cerrada", direccion="Dirección de prueba",
            horario="8:00 a 17:00", telefono="+505 8000 0003", activa=False,
        )
        usuarios = get_user_model()
        cls.admin = usuarios.objects.create_superuser(username="jefa_qa", password="Qx3-fixture-password!")
        cls.vendedor = usuarios.objects.create_user(username="vendedor_qa", password="Qx3-fixture-password!")
        cls.vendedor.groups.add(Group.objects.get(name="Vendedor"))
        PerfilSucursal.objects.create(user=cls.vendedor, sucursal=cls.sucursal)
        cls.otro = usuarios.objects.create_user(username="otro_qa", password="Qx3-fixture-password!")
        cls.otro.groups.add(Group.objects.get(name="Vendedor"))
        PerfilSucursal.objects.create(user=cls.otro, sucursal=cls.otra)

    def login(self, username):
        client = APIClient()
        response = client.post(
            "/api/auth/token/", {"username": username, "password": "Qx3-fixture-password!"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return client

    def crear_producto(self, seller, **extra):
        data = {
            "nombre": "Taza personalizada", "descripcion": "Regalo con fotografía",
            "categoria": "Regalos", "ocasion": "Graduación", "precio_orientativo": "150.00",
            "personalizacion": "Foto o nombre", **extra,
        }
        result = seller.post("/api/comercio/gestion/productos/", data, format="json")
        self.assertEqual(result.status_code, 201, result.data)
        return result.data["id"]

    def test_catalogo_publico_busqueda_sucursales_desactivacion(self):
        seller = self.login(self.vendedor.username)
        publico = APIClient()
        pk = self.crear_producto(seller, destacado=True)
        catalogo = "/api/comercio/productos/"
        sedes = publico.get("/api/comercio/sucursales/")
        self.assertEqual({item["slug"] for item in sedes.data}, {"chinandega", "masaya"})
        result = publico.get(catalogo, {"q": "taza", "categoria": "Regalos", "sucursal": "chinandega"})
        self.assertEqual([item["id"] for item in result.data], [pk])
        self.assertEqual(publico.get(catalogo + f"{pk}/").data["personalizacion"], "Foto o nombre")
        self.assertEqual(publico.get(catalogo, {"q": "zzz"}).data, [])
        self.assertEqual(publico.get("/api/comercio/gestion/productos/").status_code, 401)
        route = f"/api/comercio/gestion/productos/{pk}/"
        self.assertEqual(self.login(self.otro.username).get(route).status_code, 404)
        self.assertEqual(seller.patch(route, {"activo": False}, format="json").status_code, 200)
        self.assertEqual(publico.get(catalogo + f"{pk}/").status_code, 404)
        self.assertFalse(Producto.objects.get(pk=pk).activo)

    def test_cotizacion_sin_correo_bandeja_restringida_y_observacion(self):
        seller = self.login(self.vendedor.username)
        otro = self.login(self.otro.username)
        pk = self.crear_producto(seller)
        url = "/api/comercio/cotizaciones/"
        data = {
            "nombre": "Cliente de prueba", "telefono": "80000089", "producto": pk,
            "sucursal": self.sucursal.pk, "detalles": "Nombre en la taza",
        }
        invalid = self.client.post(url, {**data, "sucursal": self.otra.pk}, format="json")
        self.assertEqual(invalid.status_code, 400)
        created = self.client.post(url, data, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(set(created.data), {"id", "estado"})
        self.assertEqual(created.data["estado"], "pendiente")
        self.assertEqual(self.client.get(url).status_code, 405)
        route = f"/api/comercio/gestion/cotizaciones/{created.data['id']}/"
        self.assertEqual(otro.get(route).status_code, 404)
        self.assertEqual(otro.post(route + "observaciones/", {"nota": "Cruce"}, format="json").status_code, 404)
        updated = seller.patch(route, {"estado": "en_atencion"}, format="json")
        self.assertEqual(updated.status_code, 200, updated.data)
        self.assertEqual(seller.get(route).data["estado"], "en_atencion")
        note = seller.post(route + "observaciones/", {"nota": "Contactado"}, format="json")
        self.assertEqual(note.status_code, 201, note.data)
        self.assertEqual(seller.get(route + "observaciones/").data[0]["nota"], "Contactado")

    def test_precio_publicado_cambia_solo_al_aprobar_y_deja_historial(self):
        seller = self.login(self.vendedor.username)
        admin = self.login(self.admin.username)
        pk = self.crear_producto(seller)
        product = f"/api/comercio/gestion/productos/{pk}/"
        prices = "/api/comercio/gestion/precios/"
        proposed = seller.patch(product, {"precio_orientativo": "180.00"}, format="json")
        self.assertEqual(proposed.status_code, 200, proposed.data)
        self.assertEqual(proposed.data["precio_orientativo"], "150.00")
        self.assertEqual(seller.get(prices).status_code, 403)
        request_id = admin.get(prices).data[0]["id"]
        route = f"{prices}{request_id}/resolver/"
        self.assertEqual(admin.post(route, {"decision": "aprobar"}, format="json").status_code, 200)
        self.assertEqual(admin.post(route, {"decision": "rechazar"}, format="json").status_code, 409)
        self.assertEqual(self.client.get(f"/api/comercio/productos/{pk}/").data["precio_orientativo"], "180.00")
        historial = admin.get("/api/comercio/gestion/historial/")
        self.assertEqual(historial.status_code, 200)
        self.assertGreaterEqual(len(historial.data), 2)

    def test_cuentas_requieren_sucursal_y_desactivar_revoca_jwt_emitido(self):
        admin = self.login(self.admin.username)
        seller = self.login(self.vendedor.username)
        route = "/api/comercio/gestion/cuentas/"
        self.assertEqual(seller.get(route).status_code, 403)
        data = {"username": "nuevo_qa", "rol": "vendedor", "password": "Qx4-fixture-password!"}
        self.assertEqual(admin.post(route, data, format="json").status_code, 400)
        created = admin.post(route, {**data, "sucursal": self.otra.pk}, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.assertNotIn("password", created.data)
        result = admin.patch(f"{route}{self.vendedor.pk}/", {"is_active": False}, format="json")
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(seller.get("/api/comercio/gestion/productos/").status_code, 401)

    def test_perfil_comercial_no_otorga_acceso_a_leads_ajenos_del_crm(self):
        seller = self.login(self.vendedor.username)
        data = {
            "nombre": "Lead de prueba", "correo": "cliente@example.test",
            "telefono": "80000089", "interes": "Taza", "fuente": "web",
        }
        other = Lead.objects.create(**data, asignado_a=self.otro)
        created = seller.post("/api/leads/", data, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data["asignado_a"], self.vendedor.username)
        self.assertEqual([row["id"] for row in seller.get("/api/leads/").data], [created.data["id"]])
        self.assertEqual(seller.get(f"/api/leads/{other.pk}/").status_code, 404)
        reassigned = seller.put(
            f"/api/leads/{created.data['id']}/",
            {**data, "asignado_a": self.otro.username},
            format="json",
        )
        self.assertEqual(reassigned.status_code, 403)
        self.assertEqual(self.login(self.admin.username).get(f"/api/leads/{other.pk}/").status_code, 200)

    def test_solo_admin_gestiona_categorias_y_se_conservan_los_productos(self):
        seller = self.login(self.vendedor.username)
        admin = self.login(self.admin.username)
        route = "/api/comercio/gestion/categorias/"
        self.assertEqual(seller.post(route, {"nombre": "Nueva"}, format="json").status_code, 403)
        created = admin.post(route, {"nombre": "Nueva"}, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(admin.post(route, {"nombre": "nueva"}, format="json").status_code, 400)
        category = route + f"{created.data['id']}/"
        product = self.crear_producto(seller, categoria="Nueva")
        self.assertEqual(admin.patch(category, {"nombre": "Renombrada"}, format="json").status_code, 200)
        public = f"/api/comercio/productos/{product}/"
        self.assertEqual(self.client.get(public).data["categoria"], "Renombrada")
        self.assertEqual(admin.delete(category).status_code, 400)
        self.assertEqual(admin.patch(category, {"activa": False}, format="json").status_code, 200)
        self.assertEqual(self.client.get(public).status_code, 404)
        self.assertTrue(Producto.objects.filter(pk=product).exists())
        self.assertEqual(self.client.get("/api/comercio/categorias/").data[0]["nombre"], "Regalos")
        empty = admin.post(route, {"nombre": "Sin productos"}, format="json")
        self.assertEqual(admin.delete(route + f"{empty.data['id']}/").status_code, 204)
