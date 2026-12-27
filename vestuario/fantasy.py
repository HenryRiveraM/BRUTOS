from collections import Counter
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .estadisticas import temporada
from .models import EquipoFantasy, MercadoFantasy, Partido
from .plantel import FORMACIONES, POLERAS, dorsal_plantel

DEBUT = date(2026, 12, 13)
NOMBRES = {d: n for d, n, _ in POLERAS}
SANCIONES = {"amarillas": 1, "rojas": 3, "autogoles": 2, "penales": 2}


def cuentas(jugadores):
    por_dorsal = {}
    for j in jugadores:
        d = dorsal_plantel(j)
        if d in NOMBRES and (d not in por_dorsal or j.nombre.casefold() == NOMBRES[d].casefold()):
            por_dorsal[d] = j
    return por_dorsal


def guardar_incidencias(p, data, jugadores):
    if "extras_fantasy" not in data:
        return
    registrados = cuentas(jugadores)
    extras = {}
    for d in NOMBRES:
        jugo = (data.get(f"jugo_{registrados[d].pk}") if d in registrados else data.get(f"extra_{d}"))
        fila = {"rol": data.get(f"rol_{d}", "")}
        if fila["rol"] not in ("", "Arquero", "Defensa"):
            raise ValidationError("Posición Fantasy inválida.")
        for campo in [*SANCIONES, "goles", "asistencias"]:
            valor = data.get(f"{campo}_{d}") or "0"
            if not valor.isdecimal() or len(valor) > 2:
                raise ValidationError("Revisa los números de Fantasy.")
            fila[campo] = int(valor)
        if fila["amarillas"] > 2 or fila["rojas"] > 1:
            raise ValidationError("Revisa las tarjetas de Fantasy.")
        if not jugo and any(fila.values()):
            raise ValidationError(f"Marca que jugó {NOMBRES[d]} para registrar incidencias.")
        if jugo:
            fila["externo"] = d not in registrados
            if d in registrados:
                fila["jugador_id"] = registrados[d].pk
            extras[str(d)] = fila
    MercadoFantasy.objects.update_or_create(partido=p, defaults={"incidencias": extras})
    return extras


def filas_acta(p, jugadores):
    registrados = cuentas(jugadores)
    mercado = getattr(p, "mercado", None)
    extras = mercado.incidencias if mercado else {}
    return [(d, nombre, d in registrados, extras.get(str(d), {})) for d, nombre in NOMBRES.items()]


def puntuar(fila, extra, recibidos):
    puntos = 2 + 5 * fila["goles"] + 3 * fila["asistencias"]
    puntos += 5 * bool(fila.get("premio")) + 3 * ((fila.get("nota") or 0) > 9)
    if recibidos == 0:
        puntos += {"Arquero": 5, "Defensa": 4}.get(extra.get("rol"), 0)
    return puntos - sum(extra.get(k, 0) * coste for k, coste in SANCIONES.items())


def calcular_equipo(equipo, puntos):
    reservas = iter(d for d in equipo.dorsales[7:] if d in puntos)
    entradas = []
    for titular in equipo.dorsales[:7]:
        d = titular if titular in puntos else next(reservas, None)
        entradas.append((NOMBRES[titular], NOMBRES.get(d), puntos.get(d, 0)))
    return sum(fila[2] for fila in entradas), entradas


def validar(data, precios, previo):
    try:
        dorsales = [int(x) for x in data.getlist("puestos") + data.getlist("reservas")]
    except ValueError:
        raise ValidationError("Completa los siete titulares y las dos reservas.")
    if len(data.getlist("puestos")) != 7 or len(dorsales) != 9 or len(set(dorsales)) != 9 or not set(dorsales) <= NOMBRES.keys():
        raise ValidationError("Elige nueve jugadores distintos del plantel.")
    if data.get("formacion") not in FORMACIONES[7]:
        raise ValidationError("Elige una formación de fútbol 7.")
    if previo and len(set(dorsales) - set(previo.dorsales)) > 2:
        raise ValidationError("Solo puedes incorporar dos jugadores nuevos por jornada.")
    costes = {str(d): precios[str(d)] for d in dorsales}
    if sum(costes.values()) > 100:
        raise ValidationError("El equipo supera los 100 M disponibles.")
    return dorsales, costes


def resumen(partidos, fichas):
    registrados = cuentas(f.jugador for f in fichas.values())
    actas = {p.pk: {} for p in partidos}
    por_id = {j.pk: d for d, j in registrados.items()}
    dorsales_acta = {}
    for p in partidos:
        mercado = getattr(p, "mercado", None)
        if mercado:
            dorsales_acta[p.pk] = {e["jugador_id"]: int(d) for d, e in mercado.incidencias.items() if e.get("jugador_id")}
    for ficha in fichas.values():
        for fila in ficha.historial:
            pk = fila["partido"].pk
            jugador_id = ficha.jugador.pk
            d = dorsales_acta.get(pk, {}).get(jugador_id, por_id.get(jugador_id))
            if pk in actas and d in NOMBRES:
                actas[pk][d] = fila
    precios = {str(d): 9 for d in NOMBRES}
    tabla = Counter()
    anteriores = {}
    for p in partidos:
        mercado = getattr(p, "mercado", None)
        extras = mercado.incidencias if mercado else {}
        # Completar altas posteriores sin cambiar los precios ya congelados.
        p.precios = {**precios, **(mercado.precios if mercado else {})}
        p.puntos = {}
        p.resultados = []
        if not p.publicado:
            continue
        for d in NOMBRES:
            extra = extras.get(str(d), {})
            fila = actas[p.pk].get(d) or (extra if extra.get("externo") else None)
            if fila:
                p.puntos[d] = puntuar(fila, extra, p.recibidos)
            if timezone.localdate(p.inicio) == DEBUT:
                precios[str(d)] = 9 + min(6, fila["puntos"] // 3) if fila else 8
            else:
                cambio = 1 if p.puntos.get(d, 0) >= 5 else -1 if p.puntos.get(d, 0) < 2 else 0
                precios[str(d)] = max(7, min(16, precios[str(d)] + cambio))
        while sum(sorted(precios.values())[:9]) > 98:
            precios = {d: max(7, valor - 1) for d, valor in precios.items()}
        if timezone.localdate(p.inicio) == DEBUT:
            continue
        fichajes, titulares = set(), set()
        for e in p.equipos_fantasy.all():
            if e.entrenador_id not in fichas:
                continue
            total, detalle = calcular_equipo(e, p.puntos)
            fichajes.update(set(e.dorsales) - anteriores.get(e.entrenador_id, set()))
            anteriores[e.entrenador_id] = set(e.dorsales)
            titulares.update(e.dorsales[:7])
            tabla[e.entrenador_id] += total
            p.resultados.append((fichas[e.entrenador_id].jugador, total, detalle))
        p.resultados.sort(key=lambda x: -x[1])
        if p.resultados:
            def ganadores(n):
                return ", ".join(j.nombre for j, total, _ in p.resultados if total == n)

            def destacados(grupo, funcion):
                jugados = grupo.intersection(p.puntos)
                if not jugados:
                    return "Sin candidatos"
                valor = funcion(p.puntos[d] for d in jugados)
                return ", ".join(NOMBRES[d] for d in sorted(jugados) if p.puntos[d] == valor)

            ultimo = ganadores(p.resultados[-1][1]) if p.resultados[0][1] != p.resultados[-1][1] else "Sin asignar"
            p.premios = [("Pep Guardiola", ganadores(p.resultados[0][1])),
                         ("El vendehumo", ultimo),
                         ("El visionario · mejor fichaje", destacados(fichajes, max)),
                         ("El pecho frío · titular", destacados(titulares, min)),
                         ("La chela de la fecha · simbólica", ultimo)]
    return precios, registrados, [(fichas[i].jugador, n) for i, n in tabla.most_common()]


def cancha_ideal(partido):
    # La distribución es visual. Conserva los siete mejores y sus puntos.
    indices = {d: i for i, (d, _, _) in enumerate(POLERAS)}
    mercado = getattr(partido, "mercado", None)
    extras = mercado.incidencias if mercado else {}
    lineas = []
    campo = []
    arco = []
    for d, nombre, puntos in partido.ideal:
        jugador = (indices[d], d, nombre, puntos)
        rol = extras.get(str(d), {}).get("rol")
        if rol == "Arquero" and not arco:
            arco.append(jugador)
        else:
            campo.append((rol == "Defensa", jugador))
    orden = [j for _, j in sorted(campo, key=lambda fila: fila[0])]
    if len(orden) % 2:
        lineas.append(orden[:1])
        orden = orden[1:]
    lineas.extend(orden[i:i + 2] for i in range(0, len(orden), 2))
    if arco:
        lineas.append(arco)
    return lineas


def analisis(fechas, jugadores, proxima, ahora):
    mercados = [p for p in fechas if p.publicado or p.inicio <= ahora or p == proxima]
    for j in jugadores:
        clave = str(j["pk"])
        serie = [(f"Fecha {p.numero}", p.precios[clave]) for p in mercados]
        if not proxima and (not serie or serie[-1][1] != j["precio"]):
            serie.append(("Actual", j["precio"]))
        j["serie"] = serie
        j["variacion"] = j["precio"] - serie[-2][1] if len(serie) > 1 else None

    movimientos, duelos = [], []
    previo = None
    for p in fechas:
        if p.mio:
            anteriores = previo.dorsales if previo else []
            altas = [(NOMBRES[d], p.mio.costes[str(d)]) for d in p.mio.dorsales if d not in anteriores]
            bajas = [NOMBRES[d] for d in anteriores if d not in p.mio.dorsales]
            movimientos.append((p.numero, p.rival, altas, bajas, sum(p.mio.costes.values())))
            previo = p.mio
        if not p.publicado:
            continue
        mejores = sorted(p.puntos, key=lambda d: (-p.puntos[d], d))[:7]
        p.ideal = [(d, NOMBRES[d], p.puntos[d]) for d in mejores]
        p.lineas_ideal = cancha_ideal(p)
        p.total_ideal = sum(p.puntos[d] for d in mejores)
        if len(p.resultados) >= 2:
            equipos = {e.entrenador_id: e for e in p.equipos_fantasy.all()}
            duelos.append({
                "fecha": f"Fecha {p.numero} · {p.rival}",
                "equipos": [{"nombre": j.nombre, "total": total, "detalle": detalle,
                             "formacion": equipos[j.pk].formacion,
                             "coste": sum(equipos[j.pk].costes.values()),
                             "reservas": [NOMBRES[d] for d in equipos[j.pk].dorsales[7:]]}
                            for j, total, detalle in p.resultados],
            })
    return movimientos[::-1], duelos[::-1]


@login_required
@require_http_methods(["GET", "POST"])
def fantasy(request):
    if request.method == "POST" and request.user.is_staff:
        raise PermissionDenied
    fichas, _ = temporada()
    partidos = list(Partido.objects.filter(inicio__date__gte=DEBUT).select_related("mercado")
                    .prefetch_related("equipos_fantasy").order_by("inicio", "pk"))
    precios, registrados, tabla = resumen(partidos, fichas)
    fechas = [p for p in partidos if timezone.localdate(p.inicio) > DEBUT]
    ahora = timezone.now()
    proxima = next((p for p in fechas if not p.publicado and p.inicio > ahora), None)
    propios = {p.pk: e for p in fechas for e in p.equipos_fantasy.all() if e.entrenador_id == request.user.pk}
    anterior = next((propios[p.pk] for p in reversed(fechas) if p.inicio <= ahora and p.pk in propios), None)
    actual = propios.get(proxima.pk) if proxima else None
    if proxima:
        precios = proxima.precios
    costes = {**precios, **(anterior.costes if anterior else {})}
    if request.method == "POST":
        try:
            if not proxima or str(proxima.pk) != request.POST.get("partido"):
                raise ValidationError("El mercado de esa jornada está cerrado.")
            with transaction.atomic():
                p = Partido.objects.select_for_update().get(pk=proxima.pk)
                if p.publicado or p.inicio <= timezone.now() or p.inicio != proxima.inicio:
                    raise ValidationError("Cambió el horario o cerró el mercado.")
                mercado, _ = MercadoFantasy.objects.get_or_create(partido=p)
                if precios.keys() - mercado.precios.keys():
                    mercado.precios = {**precios, **mercado.precios}
                    mercado.save(update_fields=["precios"])
                dorsales, gasto = validar(request.POST, {**mercado.precios, **(anterior.costes if anterior else {})}, anterior)
                EquipoFantasy.objects.update_or_create(partido=p, entrenador=request.user, defaults={
                    "dorsales": dorsales, "costes": gasto, "formacion": request.POST["formacion"]})
            messages.success(request, "Equipo Fantasy confirmado.")
        except ValidationError as error:
            messages.error(request, error.messages[0])
        return redirect("fantasy")
    equipo = actual or anterior
    seleccion = equipo.dorsales if equipo else [None] * 9
    jugadores = [{"pk": d, "nombre": n, "polera": i, "precio": precios[str(d)], "coste": costes[str(d)],
                  "registrado": d in registrados} for i, (d, n, _) in enumerate(POLERAS)]
    for numero, p in enumerate(fechas, 2):
        p.numero = numero
        p.mio = propios.get(p.pk)
        if p.mio:
            p.nombres = [NOMBRES[d] for d in p.mio.dorsales]
    movimientos, duelos = analisis(fechas, jugadores, proxima, ahora)
    ultima = next((p for p in reversed(fechas) if p.resultados), None)
    return render(request, "fantasy.html", {
        "movimientos": movimientos, "duelos": duelos,
        "premios": ultima.premios if ultima else [], "proxima": proxima, "fechas": reversed(fechas), "tabla": tabla, "ultima": ultima,
        "equipo": equipo, "confirmado": actual, "jugadores": jugadores, "formaciones": FORMACIONES[7],
        "puestos": seleccion[:7], "reservas": seleccion[7:], "fantasy": True,
        "anteriores": anterior.dorsales if anterior else [], "costes": costes,
    })
