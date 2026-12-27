from django import template

from vestuario.plantel import POLERAS, dorsal_plantel

register = template.Library()
INDICES = {d: i for i, (d, _, _) in enumerate(POLERAS)}


@register.simple_tag
def uniforme(jugador):
    dorsal = dorsal_plantel(jugador)
    return {"indice": INDICES.get(dorsal), "dorsal": dorsal}
