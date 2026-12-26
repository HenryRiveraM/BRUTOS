from io import BytesIO

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import Jugador, Partido, Ventana


class Alta(UserCreationForm):
    first_name = forms.CharField(label="Apodo o nombre", max_length=60)
    class Meta(UserCreationForm.Meta):
        model = Jugador
        fields = ["username", "first_name", "posicion"]


class Perfil(forms.ModelForm):
    foto = forms.FileField(label="Cambiar foto", required=False)
    class Meta:
        model = Jugador
        fields = ["first_name", "posicion", "dorsal"]
        labels = {"first_name": "Apodo o nombre", "posicion": "Posición"}
        widgets = {"dorsal": forms.NumberInput(attrs={"max": 99})}

    def clean_dorsal(self):
        valor = self.cleaned_data["dorsal"]
        if valor is not None and valor > 99:
            raise ValidationError("El dorsal va del 0 al 99.")
        return valor


BOMBOS_FUTGOL = (
    ("Team Lopez", "Ke Jugadores", "Arsenal", "Wistu Machetes", "Galácticos FC", "Pakunes", "Gulag", "Paisas FC"),
    ("Atletico Cali", "LBFC", "CAPH El Barrio FC", "Sport Matozoide", "Elite RTC", "Inter Mitentes FC", "Nottingham Miedo", "Hacienda Napoles"),
    ("Oozma Kappa", "Academia HDG", "The Match FC", "Rabbits FC", "Tiquipaya United", "Champiñones FC", "Los Chingones FC", "Elite Sport"),
    ("Don Bosco", "Jueves de Frate", "Alfa Urban", "Bruto FC", "Peaky Blinders", "Cruz del Sur", "Bufalos FC", "Cocos FC"),
)
RIVALES_FUTGOL = sorted(
    (nombre for bombo in BOMBOS_FUTGOL for nombre in bombo if nombre != "Bruto FC"),
    key=str.casefold,
)
# Mantener las actas del calendario inicial en el balance histórico.
RIVALES_ANTERIORES = ("CPD", "Japas FC", "Ociosos FC", "Tugos FC", "The Match", "Wistumachetes")


class NuevaJornada(forms.ModelForm):
    rival = forms.ChoiceField(choices=[
        ("", "Selecciona un rival"),
        *((equipo, equipo) for equipo in RIVALES_FUTGOL),
        ("__otro__", "Otro equipo…"),
    ])
    otro_rival = forms.CharField(label="Nombre del otro equipo", required=False, max_length=80)

    def clean(self):
        datos = super().clean()
        if datos.get("rival") == "__otro__":
            nombre = datos.get("otro_rival")
            if nombre:
                datos["rival"] = nombre
            elif not self.has_error("otro_rival"):
                self.add_error("otro_rival", "Escribe el nombre del rival.")
        return datos

    class Meta:
        model = Partido
        fields = ["rival", "otro_rival", "cancha", "inicio", "formato"]
        labels = {"inicio": "Día y hora del partido", "formato": "Jugadores por lado"}
        widgets = {"inicio": forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})}


class FechaJornada(forms.ModelForm):
    class Meta(NuevaJornada.Meta):
        fields = ["inicio"]


class Horario(forms.Form):
    tipo = forms.ChoiceField(choices=Ventana.TIPOS, label="Formulario")
    abre = forms.DateTimeField(label="Abrir desde", required=False, widget=forms.DateTimeInput(attrs={"type": "datetime-local"}))
    cierra = forms.DateTimeField(label="Cerrar a las", widget=forms.DateTimeInput(attrs={"type": "datetime-local"}))


def imagen_web(archivo, lado=1024):
    if not archivo or archivo.size > 4 * 1024 * 1024:
        raise ValidationError("Elige una foto de hasta 4 MB.")
    try:
        with Image.open(archivo, formats=("JPEG", "PNG", "WEBP")) as original:
            if original.width * original.height > 24_000_000:
                raise ValidationError("Elige una foto de hasta 24 megapíxeles.")
            original.thumbnail((lado, lado))
            imagen = ImageOps.exif_transpose(original).convert("RGB")
            salida = BytesIO()
            imagen.save(salida, format="WEBP", quality=75)
            return salida.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        raise ValidationError("Usa una imagen JPG, PNG o WebP válida.")
