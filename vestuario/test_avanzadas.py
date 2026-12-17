from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (AlineacionReal, EquipoFantasy, Jugador, MercadoFantasy, Partido,
                     Participacion, RegistroJornada, Voto, Nota)


class AvanzadasTests(TestCase):
    def setUp(self):
        self.a = Jugador.objects.create(username="Rivera")
        self.b = Jugador.objects.create(username="Checho")
        self.url = reverse("estadisticas")
        self.ficha = reverse("ficha", args=[self.a.pk])
        self.fecha = timezone.datetime(2026, 12, 13, 12, tzinfo=timezone.get_current_timezone())
        self.client.force_login(self.a)

    def partido(self, dia, rival="Alfa Urban"):
        return Partido.objects.create(inicio=self.fecha + timedelta(days=dia),
                                      rival=rival, publicado=True, goles=3, recibidos=0)

    def test_privacidad_y_debut(self):
        self.assertContains(self.client.get(self.url), "Aún no hay resultados")
        p = self.partido(0)
        Participacion.objects.create(partido=p, jugador=self.a, jugo=True, goles=3)
        r = self.client.get(self.url)
        self.assertContains(r, "Walkover")
        self.assertEqual(r.context["ganados"], 1)
        self.assertIsNone(r.context["promedio"])
        r = self.client.get(self.ficha)
        self.assertEqual(r.context["ganados"], 0)
        self.assertEqual(r.context["logros"][5]["valor"], 2)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_ocho_logros_y_balance(self):
        otros = [self.b, Jugador.objects.create(username="Lucas"), Jugador.objects.create(username="Xavi")]
        for dia in range(1, 14):
            p = self.partido(dia)
            Participacion.objects.create(partido=p, jugador=self.a, jugo=dia <= 10,
                                         goles=3 if dia <= 4 else 0)
            if dia > 10:
                continue
            Participacion.objects.create(partido=p, jugador=self.b, jugo=True)
            for _ in range(2):
                AlineacionReal.objects.create(partido=p, formacion="2-3-1", puestos=[])
            RegistroJornada.objects.create(partido=p, chelas={"16": 2})
            MercadoFantasy.objects.create(partido=p, incidencias={"16": {"rol":"Arquero"}})
            for j in otros:
                voto = Voto.objects.create(partido=p, autor=j, elegido=self.a)
                Nota.objects.create(voto=voto, jugador=self.a, valor=dia)
            for j in [self.a, self.b]:
                EquipoFantasy.objects.create(partido=p, entrenador=j, formacion="2-3-1",
                                             dorsales=[6,16,2,7,11,9,23,17,34], costes={})
        r = self.client.get(self.ficha)
        self.assertEqual(r.context["ganados"], 8)
        self.assertEqual(r.context["promedio"], 1.2)
        self.assertEqual(r.context["notas"][0]["nota"], 1)
        datos = self.client.get(self.url).context
        self.assertEqual(datos["esquemas"][0][1]["G"], 10)
        self.assertEqual(datos["parejas"][0][2]["victorias"], 10)
        self.assertEqual(datos["ideales"][0][0], self.a)
        self.assertEqual(len(datos["ultimos"]), 5)

    def test_acta_privada(self):
        p = self.partido(1)
        p.publicado = False
        p.save()
        self.client.force_login(Jugador.objects.create(username="admin", is_staff=True))
        url = reverse("acta", args=[p.pk])
        self.client.post(url, dict(accion="acta", registro_jornada="1", walkover="on",
                                   chelas_16="20", goles="3", recibidos="0"))
        self.assertEqual(p.registro.chelas["16"], 20)
        self.assertTrue(p.registro.walkover)
        self.assertEqual(self.client.get(self.url).context["total"], 0)
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(self.ficha).context["ganados"], 0)
