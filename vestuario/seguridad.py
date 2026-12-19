import os
import re
import secrets
import unicodedata
from base64 import urlsafe_b64encode
from datetime import timedelta

import pyotp
import segno
from cryptography.fernet import Fernet, InvalidToken
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, SetPasswordForm
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from .models import Dispositivo, Intento, Jugador, SegundoFactor


def marca(tipo, dato):
    return salted_hmac('bruto.' + tipo, dato, algorithm='sha256').hexdigest()


def cifrado():
    llave = salted_hmac('bruto.segundo-factor.v1', 'totp', algorithm='sha256').digest()
    return Fernet(urlsafe_b64encode(llave))


def permitir(clave, limite):
    ahora = timezone.now()
    with transaction.atomic():
        fila, _ = Intento.objects.select_for_update().get_or_create(
            clave=clave, defaults={'vence': ahora + timedelta(minutes=10)})
        if fila.vence <= ahora:
            fila.cantidad = 0
            fila.vence = ahora + timedelta(minutes=10)
        if fila.cantidad >= limite:
            return False
        fila.cantidad += 1
        fila.save()
    if secrets.randbelow(50) == 0:
        Intento.objects.filter(vence__lte=ahora).delete()
    return True


def ingreso_permitido(request):
    nombre = unicodedata.normalize('NFKC', request.POST.get('username', '')[:512]).strip().casefold()
    origen = request.META.get('REMOTE_ADDR', '')
    if os.environ.get('VERCEL'):
        origen = request.headers.get('x-vercel-forwarded-for') or origen
    request.limite_cuenta = marca('ingreso', nombre)
    return permitir(marca('origen', origen), 80) and permitir(request.limite_cuenta, 12)


def paso_valido(secreto, codigo, ultimo):
    if not re.fullmatch('[0-9]{6}', codigo):
        return None
    otp = pyotp.TOTP(secreto)
    actual = int(timezone.now().timestamp()) // otp.interval
    for paso in (actual, actual - 1, actual + 1):
        if paso > ultimo and otp.verify(codigo, for_time=paso * otp.interval):
            return paso
    return None


@transaction.atomic
def verificar(jugador, codigo):
    factor = SegundoFactor.objects.select_for_update().filter(jugador=jugador).first()
    if not factor:
        return True
    codigo = codigo.strip().replace(' ', '').lower()
    respaldo = marca('respaldo', codigo)
    if respaldo in factor.respaldos:
        factor.respaldos.remove(respaldo)
        factor.save(update_fields=['respaldos'])
        return True
    try:
        secreto = cifrado().decrypt(factor.secreto.encode()).decode()
    except InvalidToken:
        return False
    paso = paso_valido(secreto, codigo, factor.ultimo)
    if paso is None:
        return False
    factor.ultimo = paso
    factor.save(update_fields=['ultimo'])
    return True


class Restablecer(SetPasswordForm):
    @transaction.atomic
    def save(self, commit=True):
        usuario = super().save(commit)
        if commit:
            Dispositivo.objects.filter(jugador=usuario).delete()
        return usuario


class Acceso(AuthenticationForm):
    error_messages = dict(AuthenticationForm.error_messages,
                          invalid_login='Revisa el usuario, la contraseña y, si lo activaste, el código de verificación.')

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not verificar(user, self.request.POST.get('codigo', '')):
            raise self.get_invalid_login_error()


def confirmar(request):
    if not permitir(marca('confirmacion', str(request.user.pk)), 8):
        return False
    return (request.user.check_password(request.POST.get('actual', ''))
            and verificar(request.user, request.POST.get('codigo', '')))


@login_required
@sensitive_post_parameters()
@require_http_methods(['GET', 'POST'])
def seguridad(request):
    usuario = request.user
    activo = SegundoFactor.objects.filter(jugador=usuario).exists()
    datos = {'activo': activo, 'form': PasswordChangeForm(usuario)}
    if request.method == 'GET':
        return render(request, 'seguridad.html', datos)
    accion = request.POST.get('accion')
    if accion == 'clave':
        form = PasswordChangeForm(usuario, request.POST)
        if not permitir(marca('confirmacion', str(usuario.pk)), 8):
            messages.error(request, 'Espera diez minutos antes de volver a intentar.')
        elif not form.is_valid():
            datos['form'] = form
        elif not verificar(usuario, request.POST.get('codigo', '')):
            messages.error(request, 'Comprueba el código de verificación.')
        else:
            form.save()
            update_session_auth_hash(request, usuario)
            Dispositivo.objects.filter(jugador=usuario).delete()
            messages.success(request, 'Contraseña actualizada. Las otras sesiones se cerraron. Reactiva tus avisos en Mi app.')
            return redirect('seguridad')
    elif accion == 'preparar' and not activo:
        secreto = pyotp.random_base32()
        request.session['alta_factor'] = cifrado().encrypt(secreto.encode()).decode()
        uri = pyotp.TOTP(secreto).provisioning_uri(usuario.username, issuer_name='Bruto FC')
        datos.update(qr=segno.make_qr(uri).png_data_uri(scale=5), secreto=secreto)
    elif accion in ('activar', 'desactivar') and confirmar(request):
        with transaction.atomic():
            actual = Jugador.objects.select_for_update().get(pk=usuario.pk)
            if actual.password != usuario.password or activo != SegundoFactor.objects.filter(jugador=actual).exists():
                return redirect('seguridad')
            if accion == 'activar' and not activo:
                token = request.session.pop('alta_factor', '')
                try:
                    secreto = cifrado().decrypt(token.encode(), ttl=600).decode()
                except InvalidToken:
                    secreto = None
                paso = paso_valido(secreto, request.POST.get('codigo', '').strip(), -1) if secreto else None
                if paso is None:
                    messages.error(request, 'Código inválido o vencido. Genera un QR nuevo.')
                    return redirect('seguridad')
                codigos = [secrets.token_hex(8) for _ in range(8)]
                SegundoFactor.objects.create(jugador=usuario, secreto=token, ultimo=paso,
                                             respaldos=[marca('respaldo', c) for c in codigos])
                datos.update(activo=True, codigos=codigos)
            elif accion == 'desactivar' and activo:
                SegundoFactor.objects.filter(jugador=usuario).delete()
                datos.update(activo=False)
                messages.success(request, 'Verificación en dos pasos desactivada.')
            else:
                return redirect('seguridad')
            # Renovar el hash invalida las demás sesiones y enlaces de recuperación.
            usuario.set_password(request.POST['actual'])
            usuario.save(update_fields=['password'])
            update_session_auth_hash(request, usuario)
    else:
        messages.error(request, 'Comprueba tus credenciales. Si agotaste los intentos, espera diez minutos.')
        return redirect('seguridad')
    return render(request, 'seguridad.html', datos)
