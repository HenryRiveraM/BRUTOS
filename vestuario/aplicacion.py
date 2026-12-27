import base64
import json
import re
from datetime import timedelta

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from django.contrib.auth.decorators import login_required
from django.contrib.auth.signals import user_logged_out
from django.dispatch import receiver
from django.contrib.auth.tokens import default_token_generator
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from py_vapid import Vapid
from pywebpush import WebPushException, webpush
from requests.exceptions import RequestException

from .models import ClavePush, Dispositivo, Jugador, Partido, Ventana
from django.contrib import messages
from django.shortcuts import redirect
from .seguridad import confirmar
from .views import administrador, solo_jugador

ORIGEN = 'https://brutos-fc.vercel.app'
EMISOR = 'https://token.actions.githubusercontent.com'
FIRMAS = jwt.PyJWKClient(EMISOR + '/.well-known/jwks', timeout=5)


@administrador
@require_POST
def recuperar(request):
    jugador = get_object_or_404(Jugador, pk=request.POST.get('jugador'), is_active=True,
                                is_staff=False, is_superuser=False)
    if not confirmar(request):
        messages.error(request, "Verifica tu contraseña y, si lo activaste, el código de verificación.")
        return redirect("gestion")
    ruta = reverse('restablecer', args=[urlsafe_base64_encode(str(jugador.pk).encode()),
                                        default_token_generator.make_token(jugador)])
    return render(request, 'recuperar.html', {'destino': jugador, 'enlace': request.build_absolute_uri(ruta)})


def clave():
    def generar():
        par = Vapid()
        par.generate_keys()
        return par.private_pem().decode()
    fila, _ = ClavePush.objects.get_or_create(pk=1, defaults={'privada': generar})
    return Vapid.from_pem(fila.privada.encode())


def avisos(incluir_once=False):
    ahora = timezone.now()
    for v in Ventana.objects.filter(partido__publicado=False, tipo__in=['lista', 'voto', 'once'] if incluir_once else ['lista', 'voto'],
                                     abre__lte=ahora).select_related('partido'):
        if v.abierta:
            yield (v.tipo, v.partido, v.abre, ('Alineaciones abiertas' if v.tipo == 'once' else v.get_tipo_display() + ' abierta'),
                   reverse('jornada', args=[v.partido_id]), v.cierra)
    p = Partido.objects.filter(publicado=False, inicio__gt=ahora).order_by('inicio').first()
    if p and p.inicio <= ahora + timedelta(hours=2):
        yield ('fantasy', p, p.inicio, 'Fantasy cierra a las ' + timezone.localtime(p.inicio).strftime('%H:%M'),
               reverse('fantasy'), p.inicio)


@login_required
def app(request):
    datos = {'vinculado': bool(request.session.get('dispositivo'))}
    if not request.user.is_staff:
        publica = clave().public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
        datos['publica'] = base64.urlsafe_b64encode(publica).decode().rstrip('=')
        datos['avisos'] = [(titulo, p.rival, url) for _, p, _, titulo, url, _ in avisos()]
    return render(request, 'app.html', datos)


@solo_jugador
@require_POST
def suscribir(request):
    if len(request.body) > 8192:
        return HttpResponse(status=413)
    try:
        datos = json.loads(request.body)
        endpoint = datos['endpoint']
        if not re.fullmatch(r'https://(?:fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com|'
                            r'(?:[a-z0-9-]+\.)*push\.apple\.com|[a-z0-9-]+\.notify\.windows\.com)/[\w:/%._=-]{1,1700}', endpoint):
            raise ValueError
        if datos.get('baja'):
            Dispositivo.objects.filter(endpoint=endpoint, jugador=request.user).delete()
            return JsonResponse({'ok': True})
        claves = {k: datos['keys'][k] for k in ('p256dh', 'auth')}
        for k, n in [('p256dh', 65), ('auth', 16)]:
            if not re.fullmatch(r'[A-Za-z0-9_-]{20,90}={0,2}', claves[k]):
                raise ValueError
            valor = base64.urlsafe_b64decode(claves[k] + '==')
            if k == 'p256dh':
                ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), valor)
            if len(valor) != n:
                raise ValueError
    except (KeyError, ValueError, TypeError):
        return HttpResponse(status=400)
    dispositivo, _ = Dispositivo.objects.update_or_create(
        endpoint=endpoint, defaults={'jugador': request.user, 'claves': claves})
    request.session['dispositivo'] = dispositivo.pk
    return JsonResponse({'ok': True})


@receiver(user_logged_out)
def desvincular(sender, request, user, **kwargs):
    if user and request.session.get('dispositivo'):
        Dispositivo.objects.filter(pk=request.session['dispositivo'], jugador=user).delete()


def enviar():
    pendientes = list(avisos())
    if not pendientes:
        return 0
    par = clave()
    enviados = 0
    for d in Dispositivo.objects.filter(jugador__is_active=True, jugador__is_staff=False):
        for tipo, p, marca, titulo, url, fin in pendientes:
            etiqueta = f'{tipo}-{p.pk}-{int(marca.timestamp())}'
            if etiqueta in d.enviados:
                continue
            if tipo == 'voto' and (not p.plantel.filter(jugador_id=d.jugador_id, jugo=True).exists()
                                   or p.votos.filter(autor_id=d.jugador_id).exists()):
                continue
            if tipo == 'lista' and p.plantel.filter(jugador_id=d.jugador_id, asiste__isnull=False).exists():
                continue
            ttl = int((fin - timezone.now()).total_seconds()) if fin else 3600
            if ttl <= 0:
                continue
            try:
                webpush(subscription_info={'endpoint': d.endpoint, 'keys': d.claves},
                        data=json.dumps(dict(title=titulo, body='Bruto FC vs. ' + p.rival, url=url, tag=etiqueta)),
                        vapid_private_key=par, vapid_claims={'sub': ORIGEN}, timeout=4, ttl=min(ttl, 7200))
            except WebPushException as error:
                if error.response is not None and error.response.status_code in (404, 410):
                    d.delete()
                    break
                continue
            except (RequestException, ValueError):
                continue
            d.enviados = d.enviados[-39:] + [etiqueta]
            Dispositivo.objects.filter(pk=d.pk, jugador_id=d.jugador_id).update(enviados=d.enviados)
            enviados += 1
    return enviados


@csrf_exempt
@require_POST
def programados(request):
    token = request.headers.get('Authorization', '').removeprefix('Bearer ')
    if len(token) > 16384 or token.count('.') != 2:
        return HttpResponse(status=403)
    try:
        llave = FIRMAS.get_signing_key_from_jwt(token)
        datos = jwt.decode(token, llave.key, algorithms=['RS256'], audience=ORIGEN, issuer=EMISOR,
                           options={'require': ['exp', 'iat', 'sub']})
    except (jwt.PyJWTError, ValueError):
        return HttpResponse(status=403)
    if (datos.get('workflow_ref') != 'HenryRiveraM/BRUTOS/.github/workflows/avisos.yml@refs/heads/main'
            or datos.get('event_name') not in ('schedule', 'workflow_dispatch')):
        return HttpResponse(status=403)
    return JsonResponse({'enviados': enviar()})


@solo_jugador
def notificaciones(request):
    abiertas = sorted(avisos(incluir_once=True), key=lambda a: a[2], reverse=True)
    directos = list(Partido.objects.filter(publicado=False, vivo__estado__in=["juego", "pausa"]))
    recientes = list(Partido.objects.filter(publicado=True)[:5])
    claves = [f"{tipo}-{p.pk}-{fecha.timestamp()}" for tipo, p, fecha, *_ in abiertas]
    claves.extend(f"directo-{p.pk}" for p in directos)
    claves.extend(f"resultado-{p.pk}" for p in recientes)
    if "resumen" in request.GET:
        return JsonResponse({"avisos": claves})
    return render(request, "notificaciones.html", {
        "abiertas": abiertas, "directos": directos, "recientes": recientes, "claves": claves,
    })
