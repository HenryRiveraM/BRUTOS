from functools import wraps
from io import BytesIO
from uuid import UUID

import segno
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from .respuestas import resumen
from .seguridad import Acceso, confirmar, ingreso_permitido
from .models import FotoPlantel, Intento
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from .avanzadas import individual, jornadas as jornadas_publicadas
from .estadisticas import temporada
from .fantasy import DEBUT, filas_acta, guardar_incidencias
from .plantel import FORMACIONES, POLERAS, datos_jornada, es_debut, dorsal_plantel, foto_debut, resumen_plantel
from .forms import BOMBOS_FUTGOL, RIVALES_ANTERIORES, RIVALES_FUTGOL
from .forms import Alta, FechaJornada, Horario, NuevaJornada, Perfil, imagen_web
from .models import (Alineacion, AlineacionReal, Comentario, Foto, Invitacion, Jugador, Nota, Participacion,
                     Partido, Reaccion, RegistroJornada, Ventana, Voto)



def publico(request, archivo):
    tipos = {"manifest.webmanifest": "application/manifest+json", "sw.js": "text/javascript"}
    return FileResponse((settings.BASE_DIR / archivo).open("rb"), content_type=tipos.get(archivo))


class Ingreso(LoginView):
    template_name = "login.html"
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        return reverse("gestion") if self.request.user.is_staff else super().get_default_redirect_url()

    authentication_form = Acceso

    def post(self, request, *args, **kwargs):
        if not ingreso_permitido(request):
            respuesta = render(request, self.template_name, {"form": Acceso(request), "espera": True}, status=429)
            respuesta["Retry-After"] = "600"
            return respuesta
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        Intento.objects.filter(pk=self.request.limite_cuenta).delete()
        respuesta = super().form_valid(form)
        if self.request.user.is_staff:
            self.request.session.set_expiry(8 * 3600)
        return respuesta


def solo_jugador(vista):
    @login_required
    @wraps(vista)
    def protegida(request, *args, **kwargs):
        if request.user.is_staff:
            raise PermissionDenied
        return vista(request, *args, **kwargs)
    return protegida


def administrador(vista):
    @login_required
    @wraps(vista)
    def protegida(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return vista(request, *args, **kwargs)
    return protegida


@never_cache
def codigo_invitacion(request):
    error = None
    if request.method == "POST":
        try:
            codigo = UUID(request.POST.get("codigo", "").strip())
            return redirect("alta", codigo)
        except ValueError:
            error = "Revisa el código que te compartió el administrador."
    return render(request, "codigo.html", {"error": error})


@never_cache
@transaction.atomic
def alta(request, codigo):
    invitacion = get_object_or_404(Invitacion.objects.select_for_update(), codigo=codigo, usada=False, vence__gt=timezone.now())
    form = Alta(request.POST or None)
    if request.method == "POST" and form.is_valid():
        jugador = form.save(commit=False)
        jugador.is_staff = invitacion.administrador
        jugador.save()
        invitacion.usada = True
        invitacion.save(update_fields=["usada"])
        login(request, jugador)
        if jugador.is_staff:
            request.session.set_expiry(8 * 3600)
        return redirect("gestion" if jugador.is_staff else "vestuario")
    return render(request, "alta.html", {"form": form, "invitacion": invitacion})


@login_required
def inicio(request):
    if request.user.is_staff:
        return redirect("gestion")
    fichas, premios = temporada()
    pendientes = Partido.objects.filter(publicado=False).order_by("inicio")
    siguiente = pendientes.filter(inicio__gte=timezone.now()).first() or pendientes.last()
    en_juego = pendientes.filter(vivo__estado__in=["juego", "pausa"]).select_related("vivo").first()
    ultima = Partido.objects.filter(publicado=True).first()
    ahora = timezone.now()
    abiertas = Ventana.objects.filter(Q(cierra__isnull=True) | Q(cierra__gt=ahora), partido__publicado=False, abre__lte=ahora).select_related("partido")
    return render(request, "inicio.html", {"dorsal": dorsal_plantel(request.user), "ficha": fichas[request.user.pk], "siguiente": siguiente, "en_juego": en_juego, "ultima": ultima,
                  "ganadores": premios.get(ultima.pk, []) if ultima else [], "abiertas": abiertas})


@login_required
def camino(request):
    publicados = list(Partido.objects.filter(publicado=True, goles__isnull=False, recibidos__isnull=False))
    rivales = {nombre.casefold() for nombre in (*RIVALES_FUTGOL, *RIVALES_ANTERIORES)}
    for partido in publicados:
        partido.en_liga = partido.rival.strip().casefold() in rivales
    partidos = [p for p in publicados if p.en_liga]
    ganados = sum(p.goles > p.recibidos for p in partidos)
    empates = sum(p.goles == p.recibidos for p in partidos)
    return render(request, "camino.html", {
        "bombos": BOMBOS_FUTGOL,
        "publicados": publicados, "partidos": partidos, "ganados": ganados, "empates": empates,
        "perdidos": len(partidos) - ganados - empates, "puntos": 3 * ganados + empates,
        "diferencia": sum(p.goles - p.recibidos for p in partidos),
    })


@login_required
def plantel(request):
    tarjetas, total = resumen_plantel()
    retratos = set(FotoPlantel.objects.filter(retrato__isnull=False).values_list("jugador_id", flat=True))
    for tarjeta in tarjetas:
        if tarjeta["ficha"] and tarjeta["ficha"].jugador.pk in retratos:
            tarjeta["retrato"] = tarjeta["ficha"].jugador.pk
    return render(request, "plantel.html", {
        "tarjetas": tarjetas, "total": total,
        "total_chelas": sum(t["chelas"] for t in tarjetas),
    })


@login_required
def pizarra(request):
    jugadores = [{"pk": dorsal, "nombre": nombre, "polera": indice}
                 for indice, (dorsal, nombre, _) in enumerate(POLERAS)]
    return render(request, "pizarra.html", {
        "jugadores": jugadores, "formaciones": FORMACIONES[7],
        "puestos": [77, 2, 6, 7, 16, 11, 9], "practica": True,
    })


@solo_jugador
def ranking(request):
    fichas, _ = temporada()
    return render(request, "ranking.html", {"cancha": sorted(fichas.values(), key=lambda f: -f.puntos)})


@solo_jugador
def ficha(request, pk):
    fichas, _ = temporada()
    if pk not in fichas:
        raise Http404
    datos = individual(fichas[pk], fichas, jornadas_publicadas())
    datos["dorsal"] = dorsal_plantel(fichas[pk].jugador)
    datos["cancha"] = FotoPlantel.objects.filter(jugador_id=pk, cancha__isnull=False).exists()
    datos.update(ficha=fichas[pk], foto=foto_debut(fichas[pk].jugador))
    return render(request, "ficha.html", datos)


@solo_jugador
def perfil(request):
    form = Perfil(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            if request.FILES.get("foto"):
                request.user.retrato = imagen_web(request.FILES["foto"], 300)
            form.save()
            return redirect("ficha", request.user.pk)
        except ValidationError as e:
            form.add_error("foto", e)
    return render(request, "simple.html", {"form": form, "titulo": "Editar mi ficha", "boton": "Guardar cambios"})


@solo_jugador
def retrato(request, pk):
    foto = get_object_or_404(Jugador.objects.only("retrato"), pk=pk).retrato
    if not foto:
        if FotoPlantel.objects.filter(jugador_id=pk, retrato__isnull=False).exists():
            return redirect("foto_plantel", pk, "retrato")
        return redirect("/assets/escudo-oscuro.webp")
    return HttpResponse(bytes(foto), content_type="image/webp")


@solo_jugador
def jornadas(request):
    return render(request, "jornadas.html", {"partidos": Partido.objects.all()})


@solo_jugador
def jornada(request, pk):
    p = get_object_or_404(Partido, pk=pk)
    jugados = p.plantel.filter(jugo=True, jugador__is_staff=False).select_related("jugador").defer("jugador__retrato").order_by("jugador__first_name")
    jugadores = Jugador.objects.filter(is_active=True, is_staff=False).defer("retrato").order_by("first_name", "username")
    ventanas = {v.tipo: v for v in p.ventanas.all()}
    asistencia = p.plantel.filter(jugador=request.user).first()
    equipo = p.alineaciones.filter(autor=request.user).first()
    puestos = equipo.puestos if equipo else []
    datos = {"p": p, "ventanas": ventanas, "asistencia": asistencia, "companeros": jugados.exclude(jugador=request.user),
             "votado": p.votos.filter(autor=request.user).exists(), "jugadores": jugadores, "equipo": equipo,
             "puestos": puestos or [None] * p.formato, "formaciones": FORMACIONES[p.formato],
             "comentarios": p.comentarios.select_related("autor").defer("autor__retrato").order_by("fecha"),
             "fotos": p.fotos.only("id", "autor_id").order_by("id"), "reacciones": p.reacciones.count(),
             "reaccion": p.reacciones.filter(autor=request.user).exists()}
    if p.formato == 7 and (equipo or ("once" in ventanas and ventanas["once"].abierta)):
        por_nombre = {n.casefold(): i for i, (_, nombre, alias) in enumerate(POLERAS)
                      for n in (nombre, alias) if n}
        por_dorsal = {d: i for i, (d, _, _) in enumerate(POLERAS)}
        for jugador in jugadores:
            jugador.polera = por_nombre.get(jugador.nombre.strip().casefold(), por_dorsal.get(jugador.dorsal, -1))
    if p.publicado:
        fichas, premios = temporada()
        plantillas = []
        for propuesta in p.alineaciones.order_by("autor__first_name", "pk"):
            if propuesta.autor_id in fichas:
                titulares = [(fichas[j].jugador, j == propuesta.capitan_id)
                             for j in propuesta.puestos if j in fichas]
                plantillas.append((fichas[propuesta.autor_id].jugador, titulares))
        datos["debut"] = es_debut(p)
        datos["segunda"] = (p.rival.strip().casefold() == "sport matozoide"
                            and timezone.localdate(p.inicio).isoformat() == "2026-12-19")
        datos["walkover"] = datos_jornada(p)[0]
        datos.update(ganadores=premios[pk], plantillas=plantillas,
                     resultados=[(f.jugador, fila) for f in fichas.values() for fila in f.historial if fila["partido"].pk == pk])
    return render(request, "jornada.html", datos)


def exigir_ventana(partido, tipo):
    ventana = partido.ventanas.filter(tipo=tipo).first()
    if not ventana or not ventana.abierta:
        raise ValidationError("Este formulario está cerrado.")


def entero(valor, minimo=0, maximo=99):
    try:
        numero = int(valor)
    except (ValueError, TypeError):
        numero = minimo - 1
    if not minimo <= numero <= maximo:
        raise ValidationError(f"Introduce un número entre {minimo} y {maximo}.")
    return numero


def guardar_voto(p, user, data):
    exigir_ventana(p, "voto")
    ids = set(p.plantel.filter(jugo=True, jugador__is_staff=False).values_list("jugador_id", flat=True))
    ids.discard(user.pk)
    if p.votos.filter(autor=user).exists():
        raise ValidationError("Tu voto ya está guardado.")
    elegido = entero(data.get("elegido"), 1, 2**63-1)
    if elegido not in ids:
        raise ValidationError("Elige a un compañero que haya jugado.")
    notas = {pk: entero(data.get(f"nota_{pk}"), 1, 10) for pk in ids}
    voto = Voto.objects.create(partido=p, autor=user, elegido_id=elegido)
    Nota.objects.bulk_create([Nota(voto=voto, jugador_id=pk, valor=n) for pk, n in notas.items()])


def guardar_equipo(p, user, data):
    exigir_ventana(p, "once")
    puestos = [entero(x, 1, 2**63-1) for x in data.getlist("puestos")]
    capitan = entero(data.get("capitan"), 1, 2**63-1)
    esquema = data.get("formacion")
    if len(puestos) != p.formato or len(set(puestos)) != p.formato or capitan not in puestos:
        raise ValidationError("Elige un jugador distinto por puesto y un capitán entre los titulares.")
    if esquema not in FORMACIONES[p.formato] or Jugador.objects.filter(pk__in=puestos, is_active=True, is_staff=False).count() != p.formato:
        raise ValidationError("Revisa la formación y los jugadores.")
    Alineacion.objects.update_or_create(partido=p, autor=user, defaults=dict(puestos=puestos, capitan_id=capitan, formacion=esquema))


@login_required
@require_POST
def accion(request, pk, tipo):
    if request.user.is_staff and tipo != "borrar-foto":
        raise PermissionDenied
    try:
        with transaction.atomic():
            p = get_object_or_404(Partido.objects.select_for_update(), pk=pk)
            user, data = request.user, request.POST
            if tipo == "lista":
                exigir_ventana(p, tipo)
                if data.get("asiste") not in ("si", "no"):
                    raise ValidationError("Elige tu disponibilidad.")
                Participacion.objects.update_or_create(partido=p, jugador=user, defaults={"asiste": data["asiste"] == "si"})
            elif tipo == "once":
                guardar_equipo(p, user, data)
            elif tipo == "voto":
                guardar_voto(p, user, data)
            elif tipo == "comentar":
                texto = data.get("texto", "").strip()
                if not 1 <= len(texto) <= 500:
                    raise ValidationError("El comentario debe tener entre 1 y 500 caracteres.")
                Comentario.objects.create(partido=p, autor=user, texto=texto)
            elif tipo == "reaccion":
                reaccion, nueva = Reaccion.objects.get_or_create(partido=p, autor=user)
                if not nueva:
                    reaccion.delete()
            elif tipo == "foto":
                if p.fotos.count() >= 20:
                    raise ValidationError("Este álbum ya tiene 20 fotos.")
                Foto.objects.create(autor=user, partido=p, imagen=imagen_web(request.FILES.get("foto")))
            elif tipo == "borrar-foto":
                foto = get_object_or_404(p.fotos, pk=entero(data.get("foto_id"), 1, 2**63-1))
                if foto.autor_id != user.pk and not user.is_staff:
                    raise PermissionDenied
                foto.delete()
            else:
                raise Http404
        messages.success(request, "Cambios guardados.")
    except ValidationError as e:
        messages.error(request, e.messages[0])
    return redirect("acta" if request.user.is_staff else "jornada", pk)


@login_required
def foto(request, pk):
    return HttpResponse(bytes(get_object_or_404(Foto, pk=pk).imagen), content_type="image/webp")


@login_required
@never_cache
def foto_plantel(request, pk, tipo):
    if tipo not in ("retrato", "cancha"):
        raise Http404
    imagen = FotoPlantel.objects.filter(jugador_id=pk, jugador__is_active=True).values_list(tipo, flat=True).first()
    if not imagen:
        raise Http404
    return HttpResponse(bytes(imagen), content_type="image/webp")


@administrador
@require_POST
def subir_plantel(request):
    tipo = request.POST.get("tipo")
    pk = request.POST.get("jugador", "")
    if tipo not in ("retrato", "cancha") or not pk.isdecimal() or len(pk) > 18:
        raise Http404
    jugador = get_object_or_404(Jugador, pk=pk, is_active=True, is_staff=False, is_superuser=False)
    try:
        imagen = imagen_web(request.FILES.get("foto"), 900 if tipo == "retrato" else 2000)
        FotoPlantel.objects.update_or_create(jugador=jugador, defaults={tipo: imagen})
        messages.success(request, f"Foto de {jugador.nombre} guardada.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("gestion")


@administrador
def gestion(request):
    form = NuevaJornada(request.POST or None)
    if request.method == "POST" and form.is_valid():
        return redirect("acta", form.save().pk)
    return render(request, "gestion.html", {"form": form, "partidos": Partido.objects.all(),
        "cuentas": Jugador.objects.filter(is_active=True, is_staff=False, is_superuser=False).defer("retrato"),
        "invitaciones": Invitacion.objects.filter(usada=False, administrador=False, vence__gt=timezone.now()).order_by("-pk")})


@administrador
@require_POST
def invitar(request):
    Invitacion.objects.create()
    return redirect("gestion")


@administrador
def qr(request, codigo):
    invitacion = get_object_or_404(Invitacion, codigo=codigo, usada=False, administrador=False, vence__gt=timezone.now())
    url = request.build_absolute_uri(reverse("alta", args=[invitacion.codigo]))
    png = BytesIO()
    segno.make_qr(url).save(png, kind="png", scale=5)
    return HttpResponse(png.getvalue(), content_type="image/png")


def guardar_acta(p, data, jugadores):
    extras = guardar_incidencias(p, data, jugadores) or {}
    goles = entero(data.get("goles"))
    recibidos = entero(data.get("recibidos"))
    previos = set(p.plantel.filter(jugo=True, jugador__is_staff=False).values_list("jugador_id", flat=True))
    elegidos = {j.pk for j in jugadores if data.get(f"jugo_{j.pk}")}
    if previos != elegidos and (p.publicado or p.votos.exists()):
        raise ValidationError("Con votos registrados solo puedes corregir el marcador, los goles y las asistencias.")
    filas = []
    for jugador in jugadores:
        jugo = jugador.pk in elegidos
        g = entero(data.get(f"g_{jugador.pk}") or 0)
        a = entero(data.get(f"a_{jugador.pk}") or 0)
        if not jugo and (g or a):
            raise ValidationError("Marca como participante a quien tenga goles o asistencias.")
        filas.append((jugador, jugo, g, a))
    externos = [x for x in extras.values() if x["externo"]]
    if (sum(x[2] for x in filas) + sum(x["goles"] for x in externos) > goles
            or sum(x[3] for x in filas) + sum(x["asistencias"] for x in externos) > goles
            or sum(x["autogoles"] for x in extras.values()) > recibidos):
        raise ValidationError("Revisa el marcador y los goles o asistencias asignados.")
    for jugador, jugo, g, a in filas:
        Participacion.objects.update_or_create(partido=p, jugador=jugador, defaults=dict(jugo=jugo, goles=g, asistencias=a))
    if "registro_jornada" in data:
        chelas = {str(d): entero(data.get(f"chelas_{d}") or 0) for d, _, _ in POLERAS}
        RegistroJornada.objects.update_or_create(partido=p, defaults={
            "walkover": bool(data.get("walkover")), "chelas": chelas})
    p.goles, p.recibidos = goles, recibidos
    p.save(update_fields=["goles", "recibidos"])


def programar(p, data):
    form = Horario(data)
    if not form.is_valid():
        raise ValidationError("Revisa el formulario y la hora de cierre.")
    datos = form.cleaned_data
    abre = datos["abre"] or timezone.now()
    cierra = datos["cierra"]
    tipo = datos["tipo"]
    if p.publicado or abre >= cierra or cierra <= timezone.now():
        raise ValidationError("La ventana debe cerrar en el futuro y después de la apertura.")
    if tipo in ("lista", "once") and cierra > p.inicio:
        raise ValidationError("La convocatoria y las alineaciones deben cerrar antes del inicio o a la hora del partido.")
    if tipo == "voto" and (abre < p.inicio or p.goles is None or p.plantel.filter(jugo=True).count() < 2):
        raise ValidationError("Para votar, registra el marcador, al menos dos participantes y una apertura posterior al inicio.")
    Ventana.objects.update_or_create(partido=p, tipo=tipo, defaults={"abre": abre, "cierra": cierra})


def requisito_inicio(p, tipo, ahora, participantes):
    if tipo in ("lista", "once") and ahora >= p.inicio:
        return "El partido ya empezó."
    if tipo == "voto":
        if ahora < p.inicio:
            return "Disponible después del inicio del partido."
        if p.goles is None or participantes < 2:
            return "Guarda el marcador y marca al menos dos jugadores que jugaron."
    return ""


@administrador
def acta(request, pk):
    jugadores = list(Jugador.objects.filter(is_active=True, is_staff=False).defer("retrato").order_by("first_name", "username"))
    if request.method == "POST":
        try:
            with transaction.atomic():
                p = get_object_or_404(Partido.objects.select_for_update(), pk=pk)
                tipo = request.POST.get("accion")
                if tipo == "fecha":
                    anterior = p.inicio
                    form = FechaJornada(request.POST, instance=p)
                    if not form.is_valid():
                        raise ValidationError("Introduce una fecha y una hora válidas.")
                    diferencia = p.inicio - anterior
                    p.save(update_fields=["inicio"])
                    if diferencia and not p.publicado:
                        p.ventanas.filter(Q(cierra__gt=timezone.now()) | Q(cierra__isnull=True)).update(
                            abre=F("abre") + diferencia, cierra=F("cierra") + diferencia)
                elif tipo == "acta":
                    guardar_acta(p, request.POST, jugadores)
                elif tipo == "ventana":
                    programar(p, request.POST)
                elif tipo in ("iniciar", "cerrar"):
                    formulario = request.POST.get("tipo")
                    if formulario not in dict(Ventana.TIPOS) or p.publicado:
                        raise ValidationError("Este formulario no está disponible.")
                    ahora = timezone.now()
                    if tipo == "cerrar":
                        p.ventanas.filter(tipo=formulario).filter(
                            Q(cierra__isnull=True) | Q(cierra__gt=ahora)).update(cierra=ahora)
                    else:
                        motivo = requisito_inicio(p, formulario, ahora, p.plantel.filter(jugo=True).count())
                        if motivo:
                            raise ValidationError(motivo)
                        ventana = p.ventanas.filter(tipo=formulario).first()
                        if not ventana or not ventana.abierta:
                            p.ventanas.update_or_create(tipo=formulario, defaults={
                                "abre": ahora, "cierra": None if formulario == "voto" else p.inicio,
                            })
                elif tipo == "publicar":
                    if p.goles is None or not p.plantel.filter(jugo=True).exists() or timezone.now() < p.inicio:
                        raise ValidationError("Completa el acta de un partido disputado antes de publicar.")
                    p.publicado = True
                    p.save(update_fields=["publicado"])
                else:
                    raise Http404
            messages.success(request, "Jornada actualizada.")
        except ValidationError as e:
            messages.error(request, e.messages[0])
        return redirect("acta", pk)
    p = get_object_or_404(Partido, pk=pk)
    participacion = {x.jugador_id: x for x in p.plantel.all()}
    panel = resumen(p, jugadores, participacion)
    if request.GET.get("respuestas") == "1":
        return render(request, "respuestas.html", {"p": p, "panel": panel})
    ventanas = {v.tipo: v for v in p.ventanas.all()}
    formularios = []
    ahora = timezone.now()
    participantes = sum(fila.jugo for fila in participacion.values())
    for tipo, nombre in Ventana.TIPOS:
        ventana = ventanas.get(tipo)
        abierta = bool(ventana and ventana.abierta)
        programada = bool(ventana and ahora < ventana.abre and (ventana.cierra is None or ventana.abre < ventana.cierra))
        formularios.append({"tipo": tipo, "nombre": nombre, "abierta": abierta, "programada": programada,
                            "ventana": ventana, "motivo": requisito_inicio(p, tipo, ahora, participantes)})
    walkover, chelas = datos_jornada(p)
    return render(request, "acta.html", {"p": p, "panel": panel, "walkover": walkover,
                  "chelas": [(d, n, chelas.get(d, 0)) for d, n, _ in POLERAS], "extras": filas_acta(p, jugadores) if timezone.localdate(p.inicio) > DEBUT else [], "fecha": FechaJornada(instance=p), "formularios": formularios, "filas": [(j, participacion.get(j.pk)) for j in jugadores],
                  "fotos": p.fotos.only("id").order_by("id")})


@administrador
@require_http_methods(["GET", "POST"])
def eliminar_jornada(request, pk):
    if request.method == "POST":
        if not confirmar(request):
            messages.error(request, "Confirma tu contraseña y, si lo activaste, el código de verificación.")
            return redirect("eliminar_jornada", pk)
        with transaction.atomic():
            partido = get_object_or_404(Partido.objects.select_for_update(), pk=pk)
            rival = partido.rival
            partido.delete()
        messages.success(request, f"Eliminaste la jornada contra {rival}.")
        return redirect("gestion")
    return render(request, "eliminar_jornada.html", {"p": get_object_or_404(Partido, pk=pk)})


@login_required
@require_http_methods(["GET", "POST"])
def alineacion_real(request, pk, esquema_id=None):
    p = get_object_or_404(Partido, pk=pk)
    editar = request.user.is_staff
    if not editar and (not p.publicado or not esquema_id or request.method == "POST"):
        raise PermissionDenied
    equipo = get_object_or_404(p.esquemas_reales, pk=esquema_id) if esquema_id else AlineacionReal(partido=p)
    jugadores = [{"pk": d, "nombre": n, "polera": i} for i, (d, n, _) in enumerate(POLERAS)]
    dorsales = {j["pk"] for j in jugadores}
    esquemas = FORMACIONES[p.formato]
    if request.method == "POST":
        if request.POST.get("accion") == "quitar" and equipo.pk:
            equipo.delete()
            messages.success(request, "Alineación retirada.")
            return redirect("acta", pk)
        equipo.nombre = request.POST.get("nombre", "").strip()
        equipo.formacion = request.POST.get("formacion", "")
        try:
            puestos = [int(x) for x in request.POST.getlist("puestos")]
            capitan = int(request.POST["capitan"]) if request.POST.get("capitan") else None
            equipo.puestos = puestos
            equipo.dorsal_capitan = capitan
            if not equipo.nombre or len(equipo.nombre) > 60 or equipo.formacion not in esquemas:
                raise ValidationError("Revisa el nombre y la formación.")
            if len(puestos) != p.formato or len(set(puestos)) != p.formato or not set(puestos) <= dorsales:
                raise ValidationError("Elige un jugador distinto del plantel en cada puesto.")
            if capitan is not None and capitan not in puestos:
                raise ValidationError("El capitán debe estar en cancha.")
            equipo.save()
            messages.success(request, "Alineación guardada en la jornada.")
            return redirect("acta", pk)
        except ValueError:
            messages.error(request, "Completa todos los puestos con jugadores del plantel.")
        except ValidationError as error:
            messages.error(request, error.messages[0])
    puestos = equipo.puestos or []
    return render(request, "alineacion_real.html", {
        "p": p, "equipo": equipo, "oficial": True, "jugadores": jugadores,
        "formaciones": esquemas, "puestos": puestos if len(puestos) == p.formato else [None] * p.formato,
    })
