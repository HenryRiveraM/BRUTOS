from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .models import MarcadorVivo, Partido


class Control(forms.ModelForm):
    revision = forms.IntegerField(widget=forms.HiddenInput, initial=0)
    goles = forms.IntegerField(label="Bruto FC", min_value=0, max_value=99, initial=0)
    recibidos = forms.IntegerField(label="Rival", min_value=0, max_value=99, initial=0)

    class Meta:
        model = MarcadorVivo
        fields = ["goles", "recibidos", "estado"]


def datos(p):
    if p.publicado:
        return dict(estado="Resultado oficial", goles=p.goles, rival=p.recibidos, oficial=True)
    vivo = getattr(p, "vivo", None)
    if vivo:
        return dict(estado=vivo.get_estado_display(), goles=vivo.goles, rival=vivo.recibidos)
    return dict(estado="Por comenzar", inicio=p.inicio.isoformat())


@login_required
@require_http_methods(["GET", "POST"])
def directo(request, pk):
    if request.method == "POST":
        if not request.user.is_staff:
            raise PermissionDenied
        with transaction.atomic():
            p = get_object_or_404(Partido.objects.select_for_update(), pk=pk)
            actual = getattr(p, "vivo", None)
            version = actual.version if actual else 0
            form = Control(request.POST)
            if p.publicado:
                messages.error(request, "El resultado ya es oficial.")
            elif not form.is_valid():
                messages.error(request, "Revisa el estado y los goles de ambos equipos (0 a 99).")
            elif version != form.cleaned_data["revision"]:
                messages.error(request, "El marcador cambió. Revisa el último resultado antes de guardar.")
            else:
                MarcadorVivo.objects.update_or_create(partido=p, defaults={
                    **{k: form.cleaned_data[k] for k in Control.Meta.fields}, "version": version + 1})
                messages.success(request, "Marcador actualizado.")
        return redirect("directo", pk)
    p = get_object_or_404(Partido.objects.select_related("vivo"), pk=pk)
    if "estado" in request.GET:
        return JsonResponse(datos(p))
    actual = getattr(p, "vivo", None)
    control = None
    if request.user.is_staff and not p.publicado:
        control = Control(instance=actual, initial={"revision": actual.version if actual else 0,
                                                   "estado": actual.estado if actual else "juego"})
        control.fields["recibidos"].label = p.rival
    return render(request, "directo.html", {"p": p, "datos": datos(p), "control": control})
