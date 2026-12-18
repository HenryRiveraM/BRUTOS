from datetime import date
from itertools import product

from django.utils import timezone

from .estadisticas import temporada
from .models import Partido


def formaciones(formato, favoritas):
    # La cancha tiene doce columnas. Cada línea admite de uno a cuatro jugadores.
    opciones = list(favoritas)
    for cantidad in range(2, 7 if formato == 7 else 5):
        for filas in product(range(1, 5), repeat=cantidad):
            if sum(filas) == formato - 1:
                esquema = "-".join(map(str, filas))
                if esquema not in opciones:
                    opciones.append(esquema)
    return opciones


FORMACIONES = {
    5: formaciones(5, ["1-2-1", "2-2"]),
    7: formaciones(7, ["2-3-1", "3-2-1", "4-1-1", "2-2-2", "3-1-2", "2-1-2-1", "1-3-2"]),
    8: formaciones(8, ["3-3-1", "2-3-2"]),
    11: formaciones(11, ["4-3-3", "4-4-2"]),
}

# Orden de las poleras en la lámina del club.
POLERAS = [
    (2, "Sergi", "Checho"), (4, "Nacho", ""), (6, "Seto", ""), (7, "Sebas", "Sebas7"),
    (8, "Toño", ""), (9, "Chichero", ""), (11, "Lucas", ""), (16, "Rivera", ""),
    (17, "Pofy", ""), (23, "Santi", ""), (34, "Xavi", ""), (77, "Brugui", ""),
    (21, "Maceda", ""), (5, "Junior", "Júnior"),
]


CHELAS_POR_DORSAL = {2: 2, 7: 1, 9: 4, 11: 1, 16: 2, 34: 2}
FOTOS_DEBUT = {2: 21, 6: 19, 7: 33, 9: "mvp", 11: 35, 16: 20, 17: 18, 23: 30, 34: 32}


def dorsal_plantel(jugador):
    nombre = jugador.nombre.strip().casefold()
    dorsal = next((d for d, n, a in POLERAS if nombre and nombre in (n.casefold(), a.casefold())), jugador.dorsal)
    return dorsal


def foto_debut(jugador):
    return FOTOS_DEBUT.get(dorsal_plantel(jugador))


def es_debut(p):
    return p.rival.strip().casefold() == "alfa urban" and timezone.localdate(p.inicio) == date(2026, 12, 13)


def datos_jornada(p):
    registro = getattr(p, "registro", None)
    if registro:
        return registro.walkover, {int(d): n for d, n in registro.chelas.items()}
    return (True, CHELAS_POR_DORSAL) if es_debut(p) else (False, {})


def resumen_plantel():
    fichas, _ = temporada()
    partidos = list(Partido.objects.filter(publicado=True).select_related("registro"))
    consumos = [datos_jornada(p)[1] for p in partidos]
    total = len(partidos)
    tarjetas = []
    for indice, (dorsal, nombre, alias) in enumerate(POLERAS):
        nombres = {nombre.casefold(), alias.casefold()} - {""}
        candidatos = [f for f in fichas.values() if f.jugador.nombre.strip().casefold() in nombres]
        if not candidatos:
            candidatos = [f for f in fichas.values() if f.jugador.dorsal == dorsal]
        ficha = candidatos[0] if len(candidatos) == 1 else None
        presentes = {fila["partido"].pk for fila in ficha.historial} if ficha else set()
        # Santi asistió antes de registrarse. La asistencia no otorga puntos.
        if dorsal == 23:
            presentes.update(p.pk for p in partidos if p.rival.casefold() == "alfa urban"
                             and timezone.localdate(p.inicio) == date(2026, 12, 13))
        # Junior se incorporó después del debut.
        fechas = [p for p in partidos if dorsal != 5 or not es_debut(p)]
        presentes.intersection_update(p.pk for p in fechas)
        tarjetas.append({
            "fechas": len(fechas),
            "chelas": sum(c.get(dorsal, 0) for c in consumos),
            "nombre": "Sergi (Checho)" if dorsal == 2 else nombre,
            "dorsal": dorsal, "ficha": ficha, "presentes": len(presentes),
            "porcentaje": round(100 * len(presentes) / len(fechas)) if fechas else None,
            "polera": indice, "foto": FOTOS_DEBUT.get(dorsal),
        })
    return sorted(tarjetas, key=lambda t: t["dorsal"]), total
