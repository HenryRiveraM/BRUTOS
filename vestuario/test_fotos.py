from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .models import Jugador, FotoPlantel


class FotosPlantelTest(TestCase):
    def test_fotos_privadas(self):
        junior = Jugador.objects.create(username="junior", first_name="Junior")
        admin = Jugador.objects.create(username="admin", is_staff=True)
        subir = reverse("subir_plantel")
        url = reverse("foto_plantel", args=[junior.pk, "retrato"])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(junior)
        self.assertEqual(self.client.post(subir).status_code, 403)
        self.client.force_login(admin)
        archivo = BytesIO()
        Image.new("RGB", (32, 32)).save(archivo, "JPEG")
        for tipo in ("cancha", "retrato"):
            self.client.post(subir, {"jugador": junior.pk, "tipo": tipo,
                                    "foto": SimpleUploadedFile("foto.jpg", archivo.getvalue())})
        self.assertEqual(FotoPlantel.objects.count(), 1)
        self.client.force_login(junior)
        self.assertContains(self.client.get(reverse("plantel")), url)
        ficha = self.client.get(reverse("ficha", args=[junior.pk]))
        self.assertContains(ficha, "Nº 5")
        self.assertContains(ficha, reverse("foto_plantel", args=[junior.pk, "cancha"]))
        self.assertRedirects(self.client.get(reverse("retrato", args=[junior.pk])), url)
        self.assertIn("no-store", self.client.get(url)["Cache-Control"])
