from collections import Counter

from .plantel import FORMACIONES, dorsal_plantel


def resumen(p, jugadores, participacion):
    activos = {j.pk: j for j in jugadores}
    nombres = {k: (j.nombre.casefold(), k) for k, j in activos.items()}
    asistencia = {k: getattr(participacion.get(k), "asiste", None) for k in activos}
    grupos = [(titulo, [j for j in jugadores if asistencia[j.pk] is estado])
              for estado, titulo in [(True, "Confirmados"), (False, "Ausentes"), (None, "Sin responder")]]
    arcos, campo, posiciones, capitanes, esquemas = (Counter() for _ in range(5))
    propuestas = {}
    descartadas = 0

    def dibujo(ids, esquema, capitan=None):
        lineas = []
        inicio = 0
        for cantidad in [1, *map(int, esquema.split("-"))]:
            fila = []
            for k in ids[inicio:inicio + cantidad]:
                fila.append(dict(nombre=activos[k].nombre, dorsal=dorsal_plantel(activos[k]),
                                 capitan=k == capitan, ausente=asistencia[k] is False,
                                 votos=None if capitan else (arcos if inicio == 0 else campo)[k]))
            lineas.append(fila)
            inicio += cantidad
        return dict(lineas=lineas[::-1], esquema=esquema)

    for a in p.alineaciones.filter(autor_id__in=activos).order_by("autor_id"):
        ids = a.puestos
        if (a.formacion not in FORMACIONES[p.formato] or len(ids) != p.formato
                or len(set(ids)) != p.formato or not activos.keys() >= set(ids) or a.capitan_id not in ids):
            descartadas += 1
            continue
        propuestas[a.autor_id] = dibujo(ids, a.formacion, a.capitan_id)
        arcos[ids[0]] += 1
        campo.update(ids[1:])
        for indice, k in enumerate(ids[1:], 1):
            posiciones[k] += indice
        capitanes[a.capitan_id] += 1
        esquemas[a.formacion] += 1

    datos = dict(grupos=grupos, enviados=[(j, propuestas[j.pk]) for j in jugadores if j.pk in propuestas],
                 pendientes=[j for j in jugadores if j.pk not in propuestas], descartadas=descartadas)
    if propuestas:
        arco = min(arcos, key=lambda k: (-arcos[k], nombres[k]))
        elegidos = sorted(campo.keys() - {arco}, key=lambda k: (-campo[k], nombres[k]))[:p.formato - 1]
        elegidos.sort(key=lambda k: (posiciones[k] / campo[k], nombres[k]))
        esquema = min(esquemas, key=lambda f: (-esquemas[f], f))
        datos.update(ideal=dibujo([arco, *elegidos], esquema),
                     lideres=[j.nombre for j in jugadores if capitanes[j.pk] == max(capitanes.values())],
                     votos=max(capitanes.values()))
    return datos
