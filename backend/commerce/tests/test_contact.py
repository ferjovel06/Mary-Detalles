from rest_framework.test import APITestCase

from commerce.models.contact import MensajeContacto


class PublicContactTests(APITestCase):
    url = "/api/comercio/contacto/"

    def test_accepts_message_without_account_or_phone(self):
        response = self.client.post(self.url, {
            "nombre": "Ana",
            "correo": "ana@example.test",
            "mensaje": "Quisiera información sobre una sucursal.",
        }, format="json")

        self.assertEqual(response.status_code, 201)
        message = MensajeContacto.objects.get()
        self.assertEqual(response.json(), {"id": message.pk})
        self.assertEqual(message.correo, "ana@example.test")

    def test_rejects_invalid_email_and_blank_message(self):
        response = self.client.post(self.url, {
            "nombre": "Ana", "correo": "invalido", "mensaje": "  ",
        }, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"correo", "mensaje"})
        self.assertFalse(MensajeContacto.objects.exists())

    def test_does_not_expose_received_messages(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
