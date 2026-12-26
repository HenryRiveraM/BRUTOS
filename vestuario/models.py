import uuid
from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class Jugador(AbstractUser):
    POSICIONES = [(p, p) for p in ("Arquero", "Defensa", "Medio", "Delantero")]
    posicion = models.CharField(max_length=12, choices=POSICIONES, blank=True)
    dorsal = models.PositiveSmallIntegerField(null=True, blank=True)
    retrato = models.BinaryField(null=True)

    @property
    def nombre(self):
        return self.first_name or self.username

    def __str__(self):
        return self.nombre


def en_una_semana():
    return timezone.now() + timedelta(days=7)


class Invitacion(models.Model):
    codigo = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    vence = models.DateTimeField(default=en_una_semana)
    usada = models.BooleanField(default=False)
    administrador = models.BooleanField(default=False)


class Partido(models.Model):
    rival = models.CharField(max_length=80)
    cancha = models.CharField(max_length=100)
    inicio = models.DateTimeField()
    formato = models.PositiveSmallIntegerField(choices=[(x, str(x)) for x in (5, 7, 8, 11)], default=7)
    goles = models.PositiveSmallIntegerField(null=True)
    recibidos = models.PositiveSmallIntegerField(null=True)
    publicado = models.BooleanField(default=False)

    class Meta:
        ordering = ["-inicio", "-id"]

    def __str__(self):
        return f"Bruto FC · {self.rival}"


class Ventana(models.Model):
    TIPOS = [("lista", "Convocatoria"), ("once", "Alineaciones"), ("voto", "Votación")]
    partido = models.ForeignKey(Partido, on_delete=models.CASCADE, related_name="ventanas")
    tipo = models.CharField(max_length=5, choices=TIPOS)
    abre = models.DateTimeField()
    cierra = models.DateTimeField(null=True)

    class Meta:
        unique_together = ("partido", "tipo")

    @property
    def abierta(self):
        ahora = timezone.now()
        return not self.partido.publicado and self.abre <= ahora and (self.cierra is None or ahora < self.cierra)


class Participacion(models.Model):
    partido = models.ForeignKey(Partido, on_delete=models.CASCADE, related_name="plantel")
    jugador = models.ForeignKey(Jugador, on_delete=models.PROTECT)
    asiste = models.BooleanField(null=True)
    jugo = models.BooleanField(default=False)
    goles = models.PositiveSmallIntegerField(default=0)
    asistencias = models.PositiveSmallIntegerField(default=0)

    class Meta:
        unique_together = ("partido", "jugador")


class Voto(models.Model):
    partido = models.ForeignKey(Partido, on_delete=models.CASCADE, related_name="votos")
    autor = models.ForeignKey(Jugador, on_delete=models.PROTECT, related_name="+")
    elegido = models.ForeignKey(Jugador, on_delete=models.PROTECT, related_name="nominaciones")

    class Meta:
        unique_together = ("partido", "autor")
        constraints = [models.CheckConstraint(condition=~models.Q(autor=models.F("elegido")), name="vota_a_un_companero")]


class Nota(models.Model):
    voto = models.ForeignKey(Voto, on_delete=models.CASCADE, related_name="notas")
    jugador = models.ForeignKey(Jugador, on_delete=models.PROTECT)
    valor = models.PositiveSmallIntegerField()

    class Meta:
        unique_together = ("voto", "jugador")
        constraints = [models.CheckConstraint(condition=models.Q(valor__range=(1, 10)), name="nota_de_uno_a_diez")]


class Alineacion(models.Model):
    partido = models.ForeignKey(Partido, on_delete=models.CASCADE, related_name="alineaciones")
    autor = models.ForeignKey(Jugador, on_delete=models.PROTECT)
    formacion = models.CharField(max_length=12)
    capitan = models.ForeignKey(Jugador, on_delete=models.PROTECT, related_name="+")
    # En orden de la cancha, empezando por el arco.
    puestos = models.JSONField(default=list)

    class Meta:
        unique_together = ("partido", "autor")


class Foto(models.Model):
    partido = models.ForeignKey(Partido, on_delete=models.CASCADE, related_name="fotos")
    autor = models.ForeignKey(Jugador, on_delete=models.PROTECT)
    imagen = models.BinaryField()


class Comentario(models.Model):
    partido = models.ForeignKey(Partido, on_delete=models.CASCADE, related_name="comentarios")
    autor = models.ForeignKey(Jugador, on_delete=models.PROTECT)
    texto = models.CharField(max_length=500)
    fecha = models.DateTimeField(auto_now_add=True)


class Reaccion(models.Model):
    partido = models.ForeignKey(Partido, on_delete=models.CASCADE, related_name="reacciones")
    autor = models.ForeignKey(Jugador, on_delete=models.CASCADE)
    class Meta:
        unique_together = ("partido", "autor")


class AlineacionReal(models.Model):
    partido = models.ForeignKey(Partido, on_delete=models.CASCADE, related_name="esquemas_reales")
    nombre = models.CharField(max_length=60)
    formacion = models.CharField(max_length=12)
    # Dorsales del plantel, incluidos jugadores sin cuenta, empezando por el arco.
    puestos = models.JSONField()
    dorsal_capitan = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["id"]


class MercadoFantasy(models.Model):
    partido = models.OneToOneField(Partido, on_delete=models.CASCADE, related_name="mercado")
    precios = models.JSONField(default=dict)
    incidencias = models.JSONField(default=dict)


class EquipoFantasy(models.Model):
    partido = models.ForeignKey(Partido, on_delete=models.CASCADE, related_name="equipos_fantasy")
    entrenador = models.ForeignKey(Jugador, on_delete=models.CASCADE)
    formacion = models.CharField(max_length=12)
    # Siete titulares en orden de la cancha y dos reservas en orden de ingreso.
    dorsales = models.JSONField()
    costes = models.JSONField()

    class Meta:
        unique_together = ("partido", "entrenador")


class RegistroJornada(models.Model):
    partido = models.OneToOneField(Partido, on_delete=models.CASCADE, related_name="registro")
    walkover = models.BooleanField(default=False)
    chelas = models.JSONField(default=dict)


class ClavePush(models.Model):
    privada = models.TextField()


class Dispositivo(models.Model):
    jugador = models.ForeignKey(Jugador, on_delete=models.CASCADE)
    endpoint = models.TextField(unique=True)
    claves = models.JSONField()
    enviados = models.JSONField(default=list)


class Intento(models.Model):
    clave = models.CharField(max_length=64, primary_key=True)
    vence = models.DateTimeField(db_index=True)
    cantidad = models.PositiveIntegerField(default=0)


class SegundoFactor(models.Model):
    jugador = models.OneToOneField(Jugador, on_delete=models.CASCADE)
    secreto = models.TextField()
    ultimo = models.BigIntegerField()
    respaldos = models.JSONField()


class FotoPlantel(models.Model):
    jugador = models.OneToOneField(Jugador, on_delete=models.CASCADE)
    retrato = models.BinaryField(null=True)
    cancha = models.BinaryField(null=True)


class MarcadorVivo(models.Model):
    partido = models.OneToOneField(Partido, primary_key=True, on_delete=models.CASCADE, related_name="vivo")
    estado = models.CharField(max_length=12, choices=[
        ("juego", "En juego"), ("pausa", "Descanso"), ("fin", "Final provisional")])
    goles = models.PositiveSmallIntegerField()
    recibidos = models.PositiveSmallIntegerField()
    version = models.PositiveIntegerField(default=1)
