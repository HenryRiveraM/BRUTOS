from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Alineacion, Jugador, Participacion, Partido


class RespuestasTest(TestCase):
    def test_panel(self):
        admin = Jugador.objects.create(username="admin", is_staff=True)
        js = [Jugador.objects.create(username=f"j{i}") for i in range(8)]
        p = Partido.objects.create(inicio=timezone.now(), rival="Rival", formato=7)
        url = reverse("acta", args=[p.pk])
        fragmento = url + "?respuestas=1"
        self.client.force_login(js[0])
        self.assertEqual(self.client.get(fragmento).status_code, 403)
        self.client.force_login(admin)
        self.assertContains(self.client.get(url), "Aún no hay propuestas")
        Participacion.objects.create(partido=p, jugador=js[0], asiste=True)
        Participacion.objects.create(partido=p, jugador=js[1], asiste=False)
        for i in range(2):
            Alineacion.objects.create(partido=p, autor=js[i], formacion="4-1-1",
                                      puestos=[j.pk for j in js[:6]+[js[6+i]]], capitan=js[i])
        r = self.client.get(fragmento)
        self.assertContains(r, "El siete más votado")
        self.assertNotContains(r, "Acta del partido")
        panel = r.context["panel"]
        self.assertEqual([len(lista) for _, lista in panel["grupos"]], [1, 1, 6])
        self.assertEqual(panel["lideres"], ["j0", "j1"])
        self.assertEqual(len(panel["pendientes"]), 6)
        filas = panel["ideal"]["lineas"]
        self.assertEqual([len(f) for f in filas], [1, 1, 4, 1])
        self.assertEqual(filas[-1][0]["nombre"], "j0")
        self.assertTrue(filas[-2][0]["ausente"])
        self.assertEqual(filas[0][0]["nombre"], "j6")
        self.assertContains(self.client.get(url), "Empate para capitán")
