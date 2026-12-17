from collections import Counter, defaultdict
from dataclasses import dataclass, field
from statistics import mean

from .models import Jugador, Partido


@dataclass
class Ficha:
    jugador: Jugador
    historial: list = field(default_factory=list)
    puntos: int = 0
    goles: int = 0
    asistencias: int = 0
    premios: int = 0

    @property
    def media(self):
        notas = [fila["nota"] for fila in self.historial if fila["nota"] is not None]
        return mean(notas) if notas else None


def temporada():
    fichas = {j.pk: Ficha(j) for j in Jugador.objects.filter(is_staff=False).defer("retrato").order_by("first_name", "username")}
    premios = {}
    partidos = Partido.objects.filter(publicado=True).prefetch_related("plantel", "votos__notas")
    for partido in partidos:
        notas = defaultdict(list)
        nominados = Counter()
        for voto in partido.votos.all():
            if voto.autor_id not in fichas:
                continue
            if voto.elegido_id in fichas:
                nominados[voto.elegido_id] += 1
            for nota in voto.notas.all():
                notas[nota.jugador_id].append(nota.valor)
        medias = {pk: mean(valores) for pk, valores in notas.items() if len(valores) >= 3}
        orden = {pk: (n, medias.get(pk, 0)) for pk, n in nominados.items()}
        ganadores = [pk for pk in orden if orden[pk] == max(orden.values())]
        premios[partido.pk] = [fichas[pk].jugador for pk in ganadores]
        for p in partido.plantel.all():
            if not p.jugo or p.jugador_id not in fichas:
                continue
            ficha = fichas[p.jugador_id]
            nota = medias.get(p.jugador_id)
            premio = p.jugador_id in ganadores
            total = 1 + p.goles * 3 + p.asistencias * 2 + round(nota or 0) + 3 * premio
            ficha.puntos += total
            ficha.goles += p.goles
            ficha.asistencias += p.asistencias
            ficha.premios += premio
            ficha.historial.append(dict(partido=partido, puntos=total, nota=nota, premio=premio, goles=p.goles, asistencias=p.asistencias))
    return fichas, premios
