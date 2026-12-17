from collections import Counter, defaultdict
from itertools import combinations

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .estadisticas import temporada
from .fantasy import resumen
from .models import Partido
from .plantel import datos_jornada, dorsal_plantel, es_debut


def jornadas():
    partidos = list(Partido.objects.filter(publicado=True, goles__isnull=False, recibidos__isnull=False)
                    .select_related("registro", "mercado").prefetch_related(
                        "plantel", "equipos_fantasy", "esquemas_reales").order_by("inicio", "pk"))
    for p in partidos:
        p.wo, p.chelas = datos_jornada(p)
        p.signo = "G" if p.goles > p.recibidos else "P" if p.goles < p.recibidos else "E"
    return partidos


def racha(estados, objetivo):
    mejor = actual = 0
    for valor in estados:
        actual = actual + 1 if valor is objetivo else 0
        mejor = max(mejor, actual)
    return mejor


def individual(ficha, fichas, partidos):
    resumen(partidos, fichas)
    pk = ficha.jugador.pk
    dorsal = dorsal_plantel(ficha.jugador)
    historial = {f["partido"].pk: f for f in ficha.historial}
    estados = []
    arcos = fantasy = chelas = 0
    goles = []
    for p in partidos:
        registro = next((x for x in p.plantel.all() if x.jugador_id == pk), None)
        mercado = getattr(p, "mercado", None)
        extras = mercado.incidencias if mercado else {}
        extra = next((x for x in extras.values() if x.get("jugador_id") == pk), extras.get(str(dorsal), {}))
        externo = extra.get("externo", False)
        presente = p.pk in historial or externo or (dorsal == 23 and es_debut(p))
        estados.append(True if presente else False if registro else None)
        chelas += p.chelas.get(dorsal, 0)
        if p.resultados and any(j.pk == pk and pts == p.resultados[0][1] for j, pts, _ in p.resultados):
            fantasy += 1
        if presente and not p.wo:
            goles.append(historial.get(p.pk, extra).get("goles", 0))
            if p.recibidos == 0 and extra.get("rol") == "Arquero":
                arcos += 1

    objetivos = [
        ("🧤", "Muralla", "Arcos en cero como arquero", arcos, 3),
        ("🎩", "Hat-trick", "Goles en un partido", max(goles, default=0), 3),
        ("👑", "Leyenda", "Premios Bruto del Día", ficha.premios, 5),
        ("🫡", "Incondicional", "Jornadas seguidas presente", racha(estados, True), 10),
        ("🎯", "Francotirador", "Goles en cancha", sum(goles), 10),
        ("🍺", "Barril sin fondo", "Chelas registradas", chelas, 20),
        ("👻", "El desaparecido", "Ausencias seguidas", racha(estados, False), 3),
        ("🧠", "Guardiola", "Jornadas Fantasy ganadas", fantasy, 3),
    ]
    logros = [dict(icono=i, nombre=n, texto=t, valor=v, meta=m, ganado=v >= m) for i, n, t, v, m in objetivos]
    return {"logros": logros, "ganados": sum(l["ganado"] for l in logros),
            "promedio": sum(goles) / len(goles) if goles else None,
            "notas": list(reversed(ficha.historial)), "jugados": len(goles)}


def balance():
    return {"G": 0, "E": 0, "P": 0, "partidos": []}


def colectivo(partidos, fichas):
    rivales = defaultdict(balance)
    esquemas = defaultdict(balance)
    duplas = defaultdict(Counter)
    puntos = Counter()
    cancha = []
    for p in partidos:
        rival = rivales[" ".join(p.rival.casefold().split())]
        rival["nombre"] = p.rival
        rival[p.signo] += 1
        rival["partidos"].insert(0, p)
        if p.wo:
            continue
        cancha.append(p)
        for esquema in {a.formacion for a in p.esquemas_reales.all()}:
            esquemas[esquema][p.signo] += 1
            esquemas[esquema]["partidos"].append(p)
        presentes = {f.jugador_id: f for f in p.plantel.all() if f.jugo and f.jugador_id in fichas}
        for a, b in combinations(sorted(presentes), 2):
            par = duplas[a, b]
            par["juegos"] += 1
            par["victorias"] += int(p.signo == "G")
            par["aportes"] += sum(presentes[j].goles + presentes[j].asistencias for j in (a, b))

    validos = {p.pk for p in cancha}
    for pk, f in fichas.items():
        for fila in f.historial:
            if fila["partido"].pk in validos:
                puntos[pk] += fila["puntos"]
    destacados = [(fichas[pk].jugador, pts) for pk, pts in sorted(puntos.items(), key=lambda x: (-x[1], fichas[x[0]].jugador.nombre.casefold()))[:11]]
    candidatos = [(par, datos) for par, datos in duplas.items() if datos["juegos"] >= 2]
    def clave(datos):
        return datos["victorias"], datos["aportes"], datos["juegos"]

    mejor = max((clave(d) for _, d in candidatos), default=None)
    parejas = [(fichas[a].jugador, fichas[b].jugador, d) for (a, b), d in candidatos if clave(d) == mejor]
    return {"ultimos": partidos[-5:][::-1], "total": len(partidos),
            "ganados": sum(p.signo == "G" for p in partidos),
            "empatados": sum(p.signo == "E" for p in partidos),
            "perdidos": sum(p.signo == "P" for p in partidos),
            "promedio": sum(p.goles for p in cancha) / len(cancha) if cancha else None,
            "en_contra": sum(p.recibidos for p in cancha) / len(cancha) if cancha else None,
            "en_cancha": len(cancha), "parejas": parejas, "ideales": destacados,
            "rivales": sorted(rivales.values(), key=lambda r: r["nombre"].casefold()),
            "esquemas": sorted(esquemas.items(), key=lambda item: (-item[1]["G"], item[0]))}


@login_required
def estadisticas(request):
    fichas, _ = temporada()
    datos = colectivo(jornadas(), fichas)
    return render(request, "estadisticas.html", datos)
