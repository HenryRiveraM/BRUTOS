from datetime import timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .estadisticas import temporada
from .models import Alineacion, Foto, Invitacion, Jugador, Participacion, Partido, Ventana, Voto


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class VestuarioTest(TestCase):
    def test_iconos_barra(self):
        self.client.force_login(self.jugadores[0])
        html = self.client.get(reverse("vestuario")).content.decode()
        barra = html.split('<nav class="banda"')[1].split("</nav>")[0]
        enlaces = barra.split("<a ")[1:]
        self.assertEqual(len(enlaces), 6)
        for enlace in enlaces:
            self.assertEqual(enlace.count("<svg "), 1)

    def test_experiencia_movil(self):
        url = reverse("notificaciones")
        self.assertEqual(self.client.get(url + "?resumen=1").status_code, 302)
        yo, otro = self.jugadores[:2]
        self.client.force_login(yo)
        Ventana.objects.create(partido=self.p, tipo="once", abre=timezone.now() - timedelta(hours=1))
        claves = self.client.get(url + "?resumen=1").json()["avisos"]
        self.assertEqual(len(claves), 1)
        self.assertEqual(self.client.get(url).context["claves"], claves)
        propia = self.client.get(reverse("ficha", args=[yo.pk]))
        self.assertContains(propia, "data-propios")
        self.assertContains(propia, 'id="deslizar"')
        ajena = self.client.get(reverse("ficha", args=[otro.pk]))
        self.assertNotContains(ajena, "data-propios")
        self.assertContains(ajena, 'data-foto="' + reverse("retrato", args=[yo.pk]) + '"')

    def test_poleras_acta_y_votacion(self):
        for j, nombre in zip(self.jugadores, ["Rivera", "Checho", "Brugui", "Junior"]):
            j.first_name = nombre
            j.save()
            Participacion.objects.create(partido=self.p, jugador=j, jugo=True)
        Ventana.objects.create(partido=self.p, tipo="voto", abre=timezone.now() - timedelta(minutes=1))
        self.client.force_login(self.admin)
        acta = self.client.get(reverse("acta", args=[self.p.pk]))
        self.client.force_login(self.jugadores[0])
        voto = self.client.get(reverse("jornada", args=[self.p.pk]))
        for respuesta in [acta, voto]:
            for indice, dorsal in [(0, 2), (11, 77), (13, 5)]:
                self.assertContains(respuesta, f'data-polera="{indice}" role="img" aria-label="Polera número {dorsal}"')
        self.assertContains(acta, "mini-polera", count=4)
        self.assertContains(voto, "mini-polera", count=3)

    def test_directo(self):
        url = reverse("directo", args=[self.p.pk])
        estado = url + "?estado=1"
        data = dict(goles=2, recibidos=1, estado="juego", revision=0)
        self.p.goles = 8
        self.p.recibidos = 3
        self.p.save()
        self.assertEqual(self.client.get(estado).status_code, 302)
        self.client.force_login(self.jugadores[0])
        self.assertNotIn("goles", self.client.get(estado).json())
        self.assertEqual(self.client.post(url, data).status_code, 403)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(url), "Iniciar partido")
        self.client.post(url, dict(data, goles=-1))
        self.assertNotIn("goles", self.client.get(estado).json())
        self.client.post(url, data)
        self.client.post(url, dict(data, goles=4))
        self.assertEqual(self.client.get(estado).json()["goles"], 2)
        self.client.force_login(self.jugadores[0])
        self.assertContains(self.client.get(reverse("notificaciones")), "En juego")
        self.assertContains(self.client.get(url), "2 : 1")
        self.p.refresh_from_db()
        self.assertEqual(self.p.goles, 8)
        self.p.publicado = True
        self.p.save()
        self.client.force_login(self.admin)
        self.client.post(url, dict(data, revision=1))
        self.assertEqual(self.client.get(estado).json()["goles"], 8)
        self.assertEqual(self.p.vivo.version, 1)

    @classmethod
    def setUpTestData(cls):
        cls.jugadores = [Jugador.objects.create_user(f"bfc{i}", password="test-pass", first_name=f"Jugador {i}", is_staff=False) for i in range(5)]
        cls.admin = Jugador.objects.create_user("admin", password="prueba-temporal-admin", is_staff=True)
        cls.p = Partido.objects.create(rival="Los del Sur", cancha="Cancha central", inicio=timezone.now() - timedelta(hours=2), formato=5)

    def test_dorsal_saludo(self):
        jugador = self.jugadores[0]
        self.client.force_login(jugador)
        url = reverse("vestuario")
        self.assertNotContains(self.client.get(url), "dorsal-saludo")
        jugador.first_name = "Rivera"
        jugador.save()
        self.assertContains(self.client.get(url), 'class="dorsal-saludo" aria-hidden="true">16</span>')

    def test_camino_liga(self):
        url = reverse("camino")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.jugadores[0])
        for rival, gf, gc in [("Alfa Urban", 3, 0), ("CPD", 1, 1), ("LBFC", 0, 2), ("Amistoso", 9, 0)]:
            Partido.objects.create(rival=rival, inicio=timezone.now(), publicado=True, goles=gf, recibidos=gc)
        contexto = self.client.get(url).context
        bombos = contexto["bombos"]
        self.assertEqual([len(b) for b in bombos], [8] * 4)
        self.assertEqual(len({n for b in bombos for n in b}), 32)
        self.assertIn("Bruto FC", bombos[3])
        self.assertEqual(contexto["puntos"], 4)
        self.assertEqual(contexto["diferencia"], 1)
        self.assertEqual(len(contexto["partidos"]), 3)
        self.assertEqual(len(contexto["publicados"]), 4)

    def test_selector_rivales(self):
        self.client.force_login(self.admin)
        url = reverse("gestion")
        form = self.client.get(url).context["form"]
        equipos = [valor for valor, _ in form.fields["rival"].choices if valor not in ("", "__otro__")]
        self.assertEqual(len(set(equipos)), 31)
        self.assertEqual(equipos, sorted(equipos, key=str.casefold))
        self.assertNotIn("Brutos FC", equipos)
        datos = dict(cancha="Central", inicio="2026-12-20T12:00", formato=7)
        for rival, otro in [("Alfa Urban", ""), ("__otro__", "Amistoso FC")]:
            respuesta = self.client.post(url, dict(datos, rival=rival, otro_rival=otro))
            self.assertEqual(respuesta.status_code, 302)
            self.assertTrue(Partido.objects.filter(rival=otro or rival).exists())
        respuesta = self.client.post(url, dict(datos, rival="__otro__"))
        self.assertContains(respuesta, "Escribe el nombre del rival.")

    def accion(self, tipo, data=None):
        return self.client.post(reverse("accion", args=[self.p.pk, tipo]), data or {}, follow=True)

    def configurar(self, **data):
        return self.client.post(reverse("acta", args=[self.p.pk]), data, follow=True)

    def test_recorrido_completo(self):
        self.client.force_login(self.admin)
        self.p.inicio += timedelta(days=1)
        self.p.save()
        for tipo in ("lista", "once"):
            self.configurar(accion="ventana", tipo=tipo, cierra=self.p.inicio.isoformat())
        self.client.force_login(self.jugadores[0])
        self.accion("lista", {"asiste": "si"})
        self.assertTrue(self.p.plantel.get(jugador=self.jugadores[0]).asiste)
        ids = [j.pk for j in self.jugadores]
        equipo = dict(formacion="2-2", capitan=ids[0], puestos=ids)
        self.accion("once", equipo)
        self.assertEqual(Alineacion.objects.get().puestos, ids)
        self.accion("once", {**equipo, "puestos": [ids[0]] * 5})
        self.assertEqual(Alineacion.objects.get().puestos, ids)
        self.client.force_login(self.admin)
        self.configurar(accion="cerrar", tipo="once")
        self.client.force_login(self.jugadores[0])
        self.accion("once", {**equipo, "capitan": ids[1]})
        self.assertEqual(Alineacion.objects.get().capitan_id, ids[0])

        self.p.inicio -= timedelta(days=1)
        self.p.save()
        self.client.force_login(self.admin)
        acta = {"goles": 2, "recibidos": 1, **{f"jugo_{pk}": "on" for pk in ids}, f"g_{ids[0]}": 2}
        self.configurar(accion="acta", **acta)
        self.configurar(accion="ventana", tipo="voto", cierra=(timezone.now() + timedelta(hours=6)).isoformat())
        for j in self.jugadores:
            self.client.force_login(j)
            data = {f"nota_{pk}": 8 for pk in ids if pk != j.pk}
            self.accion("voto", {**data, "elegido": j.pk})
            self.assertFalse(Voto.objects.filter(autor=j).exists())
            data["elegido"] = ids[1] if j == self.jugadores[0] else ids[0]
            self.accion("voto", data)
            self.accion("voto", data)
            self.assertEqual(Voto.objects.filter(autor=j).count(), 1)
        self.assertFalse(temporada()[1])
        self.client.force_login(self.admin)
        self.configurar(accion="publicar")
        fichas, premios = temporada()
        self.assertEqual(premios[self.p.pk], [self.jugadores[0]])
        self.assertEqual(fichas[ids[0]].puntos, 18)
        self.client.force_login(self.jugadores[0])
        jornada = self.client.get(reverse("jornada", args=[self.p.pk]))
        self.assertContains(jornada, "Alineaciones del equipo")
        self.assertContains(jornada, "Jugador 0 (C)")
        self.assertNotContains(jornada, "72 pts")
        self.assertNotContains(self.client.get(reverse("ranking")), "Por alineaciones")
        self.client.force_login(self.admin)
        self.configurar(accion="acta", **{**acta, "goles": 1, f"g_{ids[0]}": 1})
        self.assertEqual(temporada()[0][ids[0]].puntos, 15)
        self.assertRedirects(self.client.get(reverse("vestuario")), reverse("gestion"))
        self.assertEqual(self.accion("lista", {"asiste": "si"}).status_code, 403)
        for nombre in ("ranking", "perfil", "jornadas"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 403)
        self.client.force_login(self.jugadores[0])
        for nombre, args in [("ranking", []), ("vestuario", []), ("jornadas", []), ("jornada", [self.p.pk]), ("ficha", [ids[0]]), ("perfil", [])]:
            self.assertEqual(self.client.get(reverse(nombre, args=args)).status_code, 200)
        self.assertContains(self.client.get(reverse("jornada", args=[self.p.pk])), "Resultado final")

    def test_invitacion_y_permisos(self):
        self.assertEqual(self.client.get(reverse("vestuario")).status_code, 302)
        i = Invitacion.objects.create()
        url = reverse("alta", args=[i.codigo])
        datos = {"username": "pata", "first_name": "Pata", "password1": "Una-clave-super-532!", "password2": "Una-clave-super-532!", "is_staff": True}
        self.assertRedirects(self.client.post(url, datos), reverse("vestuario"))
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertFalse(Jugador.objects.get(username="pata").is_staff)
        self.assertEqual(self.client.post(reverse("invitar")).status_code, 403)
        self.assertEqual(self.configurar(accion="publicar").status_code, 403)
        self.accion("voto", {"elegido": self.admin.pk})
        self.assertFalse(Voto.objects.exists())

    def test_album_y_tablon(self):
        self.client.force_login(self.jugadores[1])
        img = BytesIO()
        Image.new("RGB", (10, 10)).save(img, format="PNG")
        self.accion("foto", {"foto": SimpleUploadedFile("test.png", img.getvalue())})
        foto = Foto.objects.get()
        url = reverse("foto", args=[foto.pk])
        self.assertEqual(self.client.get(url)["Content-Type"], "image/webp")
        self.accion("comentar", {"texto": "¡Vamos equipo!"})
        self.assertEqual(self.p.comentarios.get().texto, "¡Vamos equipo!")
        self.accion("reaccion")
        self.assertEqual(self.p.reacciones.count(), 1)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.jugadores[2])
        self.assertEqual(self.accion("borrar-foto", {"foto_id": foto.pk}).status_code, 403)
        self.client.force_login(self.admin)
        self.accion("borrar-foto", {"foto_id": foto.pk})
        self.assertFalse(Foto.objects.exists())

    def test_plazos_y_elegibilidad(self):
        self.client.force_login(self.admin)
        self.configurar(accion="ventana", tipo="voto", cierra=(timezone.now() + timedelta(hours=1)).isoformat())
        self.assertFalse(self.p.ventanas.exists())
        for j in self.jugadores[:2]:
            Participacion.objects.create(partido=self.p, jugador=j, jugo=True)
        ventana = Ventana.objects.create(partido=self.p, tipo="voto", abre=timezone.now() - timedelta(hours=1), cierra=timezone.now() + timedelta(hours=1))
        primero, segundo, votante = self.jugadores[:3]
        datos = {"elegido": primero.pk, f"nota_{primero.pk}": 10, f"nota_{segundo.pk}": 8}
        self.assertEqual(self.accion("voto", datos).status_code, 403)
        self.client.force_login(votante)
        pagina = self.client.get(reverse("jornada", args=[self.p.pk]))
        self.assertContains(pagina, reverse("retrato", args=[primero.pk]))
        self.assertNotContains(pagina, f'name="nota_{votante.pk}"')
        self.accion("voto", {**datos, "elegido": self.jugadores[3].pk})
        self.accion("voto", {**datos, f"nota_{segundo.pk}": ""})
        self.assertFalse(Voto.objects.exists())
        self.assertContains(self.accion("voto", datos), "Voto enviado")
        self.accion("voto", datos)
        voto = Voto.objects.get(partido=self.p, autor=votante)
        self.assertEqual(voto.elegido, primero)
        self.assertEqual(dict(voto.notas.values_list("jugador_id", "valor")), {primero.pk: 10, segundo.pk: 8})
        ventana.cierra = timezone.now()
        ventana.save()
        self.client.force_login(segundo)
        self.accion("voto", {"elegido": primero.pk, f"nota_{primero.pk}": 9})
        self.assertFalse(Voto.objects.filter(autor=segundo).exists())

    def test_admin_edita_fecha_en_hora_boliviana(self):
        inicio = timezone.now().replace(second=0, microsecond=0) + timedelta(days=2)
        self.p.inicio = inicio
        self.p.save(update_fields=["inicio"])
        ventana = Ventana.objects.create(partido=self.p, tipo="once", abre=inicio-timedelta(days=1), cierra=inicio)
        cierre = inicio - timedelta(days=3)
        cerrada = Ventana.objects.create(partido=self.p, tipo="lista", abre=cierre-timedelta(hours=1), cierra=cierre)
        nueva = inicio + timedelta(days=1, hours=2)
        datos = {"accion": "fecha", "inicio": timezone.localtime(nueva).strftime("%Y-%m-%dT%H:%M")}
        self.client.force_login(self.jugadores[0])
        self.assertEqual(self.configurar(**datos).status_code, 403)
        self.client.force_login(self.admin)
        self.assertContains(self.configurar(accion="fecha", inicio="incorrecta"), "Introduce una fecha")
        self.p.refresh_from_db()
        self.assertEqual(self.p.inicio, inicio)
        self.assertContains(self.configurar(**datos), datos["inicio"])
        self.p.refresh_from_db()
        ventana.refresh_from_db()
        cerrada.refresh_from_db()
        self.assertEqual(self.p.inicio, nueva)
        self.assertEqual(ventana.abre, nueva - timedelta(days=1))
        self.assertEqual(ventana.cierra, nueva)
        self.assertEqual(cerrada.cierra, cierre)

    def test_eliminacion_confirmada_y_limitada_a_la_jornada(self):
        self.p.publicado = True
        self.p.save(update_fields=["publicado"])
        jugador = self.jugadores[0]
        Participacion.objects.create(partido=self.p, jugador=jugador, jugo=True, goles=1)
        otra = Partido.objects.create(rival="Otro rival", cancha="Central", inicio=timezone.now())
        foto = Foto.objects.create(partido=self.p, autor=jugador, imagen=b"foto")
        url = reverse("eliminar_jornada", args=[self.p.pk])
        self.client.force_login(jugador)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(url), "Eliminar definitivamente")
        self.assertTrue(Partido.objects.filter(pk=self.p.pk).exists())
        self.assertEqual(temporada()[0][jugador.pk].goles, 1)
        self.assertRedirects(self.client.post(url), url)
        self.assertTrue(Partido.objects.filter(pk=self.p.pk).exists())
        self.assertRedirects(self.client.post(url, {"actual": "prueba-temporal-admin"}), reverse("gestion"))
        self.assertFalse(Partido.objects.filter(pk=self.p.pk).exists())
        self.assertFalse(Foto.objects.filter(pk=foto.pk).exists())
        self.assertTrue(Partido.objects.filter(pk=otra.pk).exists())
        self.assertEqual(temporada()[0][jugador.pk].goles, 0)

    def test_botones_de_formularios(self):
        self.client.force_login(self.admin)
        self.p.inicio = timezone.now() + timedelta(hours=1)
        self.p.save(update_fields=["inicio"])
        pagina = self.configurar(accion="iniciar", tipo="lista")
        self.assertContains(pagina, 'aria-label="Cerrar Convocatoria"')
        self.assertEqual(self.p.ventanas.get(tipo="lista").cierra, self.p.inicio)
        self.configurar(accion="cerrar", tipo="lista")
        self.assertFalse(self.p.ventanas.get(tipo="lista").abierta)
        self.configurar(accion="iniciar", tipo="once")
        self.assertTrue(self.p.ventanas.get(tipo="once").abierta)
        self.configurar(accion="iniciar", tipo="voto")
        self.assertFalse(self.p.ventanas.filter(tipo="voto").exists())

        self.p.inicio -= timedelta(hours=2)
        self.p.save(update_fields=["inicio"])
        self.configurar(accion="acta", goles=0, recibidos=0,
                        **{f"jugo_{j.pk}": "on" for j in self.jugadores[:2]})
        self.configurar(accion="iniciar", tipo="voto")
        self.assertIsNone(self.p.ventanas.get(tipo="voto").cierra)
        self.client.force_login(self.jugadores[2])
        self.assertContains(self.client.get(reverse("vestuario")), "Calificar la jornada")
        self.assertEqual(self.configurar(accion="cerrar", tipo="voto").status_code, 403)
        self.client.force_login(self.admin)
        self.configurar(accion="cerrar", tipo="voto")
        self.assertFalse(self.p.ventanas.get(tipo="voto").abierta)
        self.configurar(accion="iniciar", tipo="voto")
        self.configurar(accion="publicar")
        self.configurar(accion="iniciar", tipo="voto")
        self.assertFalse(Ventana.objects.get(partido=self.p, tipo="voto").abierta)

    def test_plantel_y_asistencia_sin_cuenta(self):
        url = reverse("plantel")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.p.inicio = timezone.datetime(2026, 12, 13, 12, tzinfo=timezone.get_current_timezone())
        self.p.rival = "Alfa Urban"
        self.p.publicado = True
        self.p.save()
        jugador = self.jugadores[0]
        jugador.first_name = "Checho"
        jugador.save()
        Participacion.objects.create(partido=self.p, jugador=jugador, jugo=True)
        self.client.force_login(jugador)
        respuesta = self.client.get(url)
        self.assertContains(respuesta, "Sergi (Checho)")
        tarjetas = {t["dorsal"]: t for t in respuesta.context["tarjetas"]}
        self.assertEqual(len(tarjetas), 14)
        self.assertContains(respuesta, "12 chelas")
        self.assertContains(respuesta, "🍺 Chelas", count=14)
        self.assertEqual(tarjetas[5]["nombre"], "Junior")
        self.assertIsNone(tarjetas[5]["ficha"])
        self.assertIsNone(tarjetas[5]["porcentaje"])
        self.assertContains(self.client.get(reverse("pizarra")), "Junior")
        conteo = {2: 2, 7: 1, 9: 4, 11: 1, 16: 2, 34: 2}
        for dorsal, tarjeta in tarjetas.items():
            self.assertEqual(tarjeta["chelas"], conteo.get(dorsal, 0))
        self.assertEqual(tarjetas[21]["nombre"], "Maceda")
        self.assertEqual(tarjetas[21]["porcentaje"], 0)
        self.assertIsNone(tarjetas[21]["ficha"])
        self.assertContains(self.client.get(reverse("pizarra")), "Maceda")
        self.assertEqual(tarjetas[2]["ficha"].jugador, jugador)
        self.assertEqual(tarjetas[23]["porcentaje"], 100)
        self.assertIsNone(tarjetas[23]["ficha"])
        self.assertEqual(tarjetas[4]["porcentaje"], 0)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(url), "Nuestro plantel")

    def test_alineaciones_reales(self):
        self.p.formato = 7
        self.p.save()
        url = reverse("nueva_real", args=[self.p.pk])
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(url), "Guardar alineación")
        datos = dict(nombre="Inicio", puestos=[6, 2, 16, 11, 7, 23, 9], formacion="2-3-1", capitan=16)
        self.client.post(url, dict(datos, puestos=[6] * 7))
        self.client.post(url, dict(datos, capitan=77))
        self.assertFalse(self.p.esquemas_reales.exists())
        self.assertRedirects(self.client.post(url, datos), reverse("acta", args=[self.p.pk]))
        a = self.p.esquemas_reales.get()
        editar = reverse("real", args=[self.p.pk, a.pk])
        self.assertContains(self.client.get(editar), 'value="16" selected')
        self.client.force_login(self.jugadores[0])
        self.assertEqual(self.client.get(editar).status_code, 403)
        self.p.publicado = True
        self.p.save()
        self.client.force_login(self.admin)
        self.client.post(url, dict(datos, nombre="Cierre", capitan=""))
        self.client.post(editar, dict(datos, formacion="3-2-1"))
        a.refresh_from_db()
        self.assertEqual(a.formacion, "3-2-1")
        self.assertEqual(self.p.esquemas_reales.count(), 2)
        self.assertFalse(self.p.alineaciones.exists())
        self.client.force_login(self.jugadores[0])
        self.assertContains(self.client.get(reverse("jornada", args=[self.p.pk])), "Cierre")
        self.assertContains(self.client.get(editar), "fieldset disabled")
        self.assertEqual(self.client.post(editar, datos).status_code, 403)
        self.client.force_login(self.admin)
        self.client.post(editar, {"accion": "quitar"})
        self.assertEqual(self.p.esquemas_reales.count(), 1)
