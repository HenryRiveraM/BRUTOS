import json
import base64
from datetime import timedelta
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .aplicacion import enviar
from .models import Dispositivo, Jugador, Partido, Ventana, Participacion


class AppTests(TestCase):
    def setUp(self):
        self.a = Jugador.objects.create_user(username="Rivera", password="inicial-Largo10")
        self.admin = Jugador.objects.create_user(username="gestor", password="prueba-temporal-admin", is_staff=True)
        self.client.force_login(self.a)
        self.p = Partido.objects.create(inicio=timezone.now()+timedelta(minutes=90), rival="Cocos")

    def test_app(self):
        self.assertContains(self.client.get(reverse("app")), "Activar avisos")
        self.assertContains(self.client.get(reverse("ficha", args=[self.a.pk])), "Compartir mi ficha")
        self.assertContains(self.client.get(reverse("jornada", args=[self.p.pk])), "Crear publicación")
        self.assertEqual(self.client.get('/sw.js')['Content-Type'], 'text/javascript')
        self.assertEqual(json.loads(b''.join(self.client.get('/manifest.webmanifest').streaming_content))['display'], 'standalone')
        self.assertEqual(self.client.post('/avisos/programados/').status_code, 403)

    def test_enlace(self):
        url = reverse("recuperar")
        self.assertEqual(self.client.post(url, {'jugador':self.a.pk}).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(url, {'jugador':self.admin.pk}).status_code, 404)
        self.assertRedirects(self.client.post(url, {'jugador':self.a.pk}), reverse('gestion'))
        enlace = self.client.post(url, {'jugador':self.a.pk,'actual':'prueba-temporal-admin'}).context['enlace']
        self.client.logout()
        pagina = self.client.get(enlace, follow=True)
        self.assertTrue(pagina.context['validlink'])
        clave = 'otro-Cambio-812a!'
        r = self.client.post(pagina.request['PATH_INFO'], dict(new_password1=clave,new_password2=clave))
        self.assertEqual(r.status_code, 302)
        self.assertFalse(self.client.get(enlace, follow=True).context['validlink'])
        self.assertTrue(self.client.login(username='Rivera', password=clave))

    @patch('vestuario.aplicacion.webpush')
    def test_avisos(self, push):
        url = reverse('suscribir')
        info = dict(endpoint='https://fcm.googleapis.com/fcm/send/ejemplo',
                    keys={k:base64.urlsafe_b64encode(bytes(n)).decode() for k,n in [('p256dh',65),('auth',16)]})
        publica = ec.generate_private_key(ec.SECP256R1()).public_key()
        info['keys']['p256dh'] = base64.urlsafe_b64encode(
            publica.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)).decode()
        self.assertEqual(self.client.post(url, dict(info,endpoint='https://example.org/x'),content_type='application/json').status_code,400)
        self.assertEqual(self.client.post(url, info, content_type='application/json').status_code,200)
        for tipo in ['lista','voto']:
            Ventana.objects.create(partido=self.p, tipo=tipo, abre=timezone.now(), cierra=self.p.inicio)
        self.assertEqual(enviar(),2)
        self.assertEqual(enviar(),0)
        Participacion.objects.create(partido=self.p,jugador=self.a,jugo=True)
        self.assertEqual(enviar(),1)
        self.assertEqual(push.call_count,3)
        self.client.post(url, dict(info,baja=True), content_type='application/json')
        self.assertFalse(Dispositivo.objects.exists())
