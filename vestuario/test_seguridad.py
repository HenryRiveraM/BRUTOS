from datetime import timedelta
from unittest.mock import patch

import pyotp
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Jugador, SegundoFactor, Intento


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class SeguridadTests(TestCase):
    def setUp(self):
        self.clave = 'Una-frase-local-de-pruebas!'
        self.j = Jugador.objects.create_user('Prueba', password=self.clave)
        self.url = reverse('seguridad')
        self.login = reverse('entrar')
        self.datos = dict(username=self.j.username, password=self.clave)
        self.client.force_login(self.j)

    def test_dos_pasos(self):
        anterior = Client()
        anterior.force_login(self.j)
        qr = self.client.post(self.url, dict(accion='preparar'))
        self.assertContains(qr, 'data:image/png')
        secreto = qr.context['secreto']
        otp = pyotp.TOTP(secreto)
        codigo = otp.now()
        r = self.client.post(self.url, dict(accion='activar', actual=self.clave, codigo=codigo))
        respaldo = r.context['codigos'][0]
        self.assertNotIn(respaldo, SegundoFactor.objects.get().respaldos)
        self.assertNotContains(self.client.get(self.url), respaldo)
        self.assertEqual(anterior.get(self.url).status_code, 302)
        self.client.logout()
        self.assertEqual(self.client.post(self.login, self.datos).status_code, 200)
        self.assertEqual(self.client.post(self.login, dict(self.datos,codigo=codigo)).status_code, 200)
        siguiente = timezone.now()+timedelta(seconds=31)
        with patch('django.utils.timezone.now', return_value=siguiente):
            self.assertEqual(self.client.post(self.login, dict(self.datos,codigo=otp.at(siguiente))).status_code,302)
        self.client.logout()
        self.assertEqual(self.client.post(self.login, dict(self.datos, codigo=respaldo)).status_code,302)
        self.client.logout()
        self.assertEqual(self.client.post(self.login, dict(self.datos, codigo=respaldo)).status_code,200)

    def test_limite_compartido(self):
        self.client.logout()
        for _ in range(12):
            Client().post(self.login, dict(self.datos, password='prueba'))
        self.assertEqual(self.client.post(self.login, self.datos).status_code,429)
        Intento.objects.update(vence=timezone.now()-timedelta(minutes=1))
        self.assertEqual(self.client.post(self.login, self.datos).status_code,302)

    def test_cabeceras_y_csrf(self):
        for url in ['/',self.url, self.login, reverse('app'), reverse('pizarra')]:
            r = self.client.get(url)
            self.assertIn("script-src 'self'", r['Content-Security-Policy'])
            if url != '/':
                self.assertIn('no-store', r['Cache-Control'])
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.j)
        self.assertEqual(c.post(self.url, {'accion':'preparar'}).status_code,403)

    def test_cambio_clave(self):
        otra = Client()
        otra.force_login(self.j)
        nueva = 'nueva-frase-larga-y-segura!'
        r = self.client.post(self.url, dict(accion='clave',old_password=self.clave,
                                           new_password1=nueva,new_password2=nueva))
        self.assertRedirects(r,self.url)
        self.assertEqual(otra.get(self.url).status_code,302)
