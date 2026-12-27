from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .fantasy import calcular_equipo, puntuar
from .models import EquipoFantasy, Jugador, Partido, Participacion, MercadoFantasy


class FantasyTests(TestCase):
    def setUp(self):
        self.url = reverse("fantasy")
        self.admin = Jugador.objects.create(username="staff", is_staff=True)
        self.a = Jugador.objects.create(username="Rivera")
        self.b = Jugador.objects.create(username="Checho")
        self.ahora = timezone.datetime(2026, 12, 17, 12, tzinfo=timezone.get_current_timezone())
        from unittest.mock import patch
        reloj = patch("django.utils.timezone.now", return_value=self.ahora)
        reloj.start()
        self.addCleanup(reloj.stop)
        debut = Partido.objects.create(pk=1, rival="Alfa Urban", inicio=timezone.datetime(
            2026, 12, 13, 12, tzinfo=timezone.get_current_timezone()), publicado=True, goles=3, recibidos=0)
        Participacion.objects.create(partido=debut, jugador=self.a, jugo=True, goles=3)
        self.p = Partido.objects.create(pk=2, rival="Sport Matozoide", inicio=self.ahora + timedelta(days=2))
        self.data = dict(partido=2, formacion="2-3-1", puestos=[6, 16, 2, 7, 11, 9, 23], reservas=[17, 34])
        self.client.force_login(self.a)

    def test_formaciones_por_lineas(self):
        from .plantel import FORMACIONES
        for formato, esquemas in FORMACIONES.items():
            self.assertEqual(len(esquemas), len(set(esquemas)))
            for esquema in esquemas:
                filas = list(map(int, esquema.split("-")))
                self.assertEqual(sum(filas), formato - 1)
                self.assertTrue(all(1 <= n <= 4 for n in filas))
                self.assertLessEqual(len(esquema), 12)
        pizarra = self.client.get(reverse("pizarra"))
        self.assertContains(pizarra, "Crear formación")
        self.assertContains(pizarra, "Crear la mía")
        self.assertNotContains(self.client.get(self.url), "Crear la mía")
        self.assertContains(pizarra, "4-1-1")
        for esquema in ("4-1-1", "1-1-2-1-1"):
            self.client.post(self.url, dict(self.data, formacion=esquema))
            self.assertEqual(EquipoFantasy.objects.get().formacion, esquema)
        self.client.post(self.url, dict(self.data, formacion="4-2-1"))
        self.assertEqual(EquipoFantasy.objects.get().formacion, "1-1-2-1-1")

    def test_alta_en_mercado_abierto(self):
        mercado = MercadoFantasy.objects.create(partido=self.p, precios={"16": 11})
        self.assertContains(self.client.get(self.url), "Junior")
        self.client.post(self.url, dict(self.data, reservas=[5, 34]))
        mercado.refresh_from_db()
        self.assertEqual(mercado.precios["16"], 11)
        self.assertEqual(EquipoFantasy.objects.get().costes["5"], mercado.precios["5"])
        junior = Jugador.objects.create(username="junior5", dorsal=5)
        tarjetas = self.client.get(reverse("plantel")).context["tarjetas"]
        self.assertEqual([t["ficha"].jugador for t in tarjetas if t["dorsal"] == 5], [junior])

    def test_compartido_y_cierre(self):
        self.assertFalse(self.client.get(self.url).context["tabla"])
        for user in (self.a, self.b):
            self.client.force_login(user)
            self.client.post(self.url, self.data)
        self.assertEqual(EquipoFantasy.objects.count(), 2)
        self.assertEqual(self.p.mercado.precios["16"], 12)
        self.assertFalse(self.client.get(self.url).context["duelos"])
        self.p.inicio = self.ahora - timedelta(minutes=1)
        self.p.save()
        self.client.post(self.url, dict(self.data, formacion="3-2-1"))
        self.assertEqual(EquipoFantasy.objects.filter(formacion="2-3-1").count(), 2)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("acta", args=[2])), "Posiciones y sanciones")
        self.client.post(reverse("acta", args=[2]), {"accion": "acta", "goles": 1, "recibidos": 0,
            f"jugo_{self.a.pk}": "on", "extras_fantasy": 1, "rol_16": "Defensa", "extra_17": 1, "goles_17": 1})
        self.client.post(reverse("acta", args=[2]), {"accion": "publicar"})
        r = self.client.get(self.url)
        self.assertEqual([pts for _, pts in r.context["tabla"]], [13, 13])
        self.assertContains(r, "Pep Guardiola")
        self.assertEqual([e["total"] for e in r.context["duelos"][0]["equipos"]], [13, 13])
        self.assertEqual([d for d, _, _ in r.context["ultima"].ideal], [17, 16])
        self.assertContains(r, "Equipo ideal · 13 pts")
        self.assertContains(r, 'aria-label="Equipo ideal de la fecha 2"')
        self.assertContains(r, 'aria-label="Polera número 16"')
        self.assertContains(r, 'Rivera <b>6 pts</b>')
        rivera = next(j for j in r.context["jugadores"] if j["pk"] == 16)
        self.assertEqual(rivera["serie"], [("Fecha 2", 12), ("Actual", 13)])
        self.assertEqual(rivera["variacion"], 1)

    def test_validacion_y_fichajes(self):
        self.client.post(self.url, dict(self.data, reservas=[16, 9]))
        self.client.post(self.url, dict(self.data, partido=1))
        self.client.post(self.url, dict(self.data, reservas=[0, 99]))
        self.assertFalse(EquipoFantasy.objects.exists())
        m = MercadoFantasy.objects.create(partido=self.p, precios={str(i): 12 for i in range(100)})
        self.client.post(self.url, self.data)
        self.assertFalse(EquipoFantasy.objects.exists())
        m.precios = {}
        m.save()
        self.client.post(self.url, self.data)
        self.p.inicio = self.ahora - timedelta(minutes=1)
        self.p.save()
        nuevo = Partido.objects.create(pk=3, inicio=self.ahora + timedelta(days=3))
        self.client.post(self.url, dict(self.data, partido=3, puestos=[4, 8, 77, 7, 11, 9, 23]))
        self.assertFalse(nuevo.equipos_fantasy.exists())
        self.client.post(self.url, dict(self.data, partido=3, reservas=[4, 8]))
        self.assertEqual(nuevo.equipos_fantasy.count(), 1)
        cambios = self.client.get(self.url).context["movimientos"]
        self.assertEqual([len(fila[2]) for fila in cambios], [2, 9])
        self.assertEqual(len(cambios[0][3]), 2)
        self.client.force_login(self.b)
        self.assertFalse(self.client.get(self.url).context["movimientos"])

    def test_cancha_ideal(self):
        from .fantasy import cancha_ideal, NOMBRES
        MercadoFantasy.objects.create(partido=self.p, incidencias={"6": {"rol": "Arquero"}})
        self.p.ideal = [(d, NOMBRES[d], 8-i) for i, d in enumerate(self.data["puestos"])]
        lineas = cancha_ideal(self.p)
        self.assertEqual([len(l) for l in lineas], [2, 2, 2, 1])
        self.assertEqual(lineas[-1][0][1], 6)
        self.assertCountEqual([j[1:] for l in lineas for j in l], self.p.ideal)

    def test_puntos(self):
        self.assertEqual(puntuar(dict(goles=1, asistencias=1, nota=9.1, premio=True),
                                 dict(rol="Arquero", amarillas=1, penales=1), 0), 20)
        equipo = EquipoFantasy(dorsales=[6, 16, 2, 7, 11, 9, 23, 17, 34])
        total, detalle = calcular_equipo(equipo, {16: 0, 17: 7, 34: -1})
        self.assertEqual(total, 6)
        self.assertEqual([j for _, j, _ in detalle[:3]], ["Pofy", "Rivera", "Xavi"])
