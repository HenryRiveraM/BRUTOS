from django.core.management.base import BaseCommand
from django.urls import reverse
from vestuario.models import Invitacion


class Command(BaseCommand):
    help = "Crea un enlace de un solo uso para dar de alta a un administrador."

    def add_arguments(self, parser):
        parser.add_argument("--sitio", default="http://127.0.0.1:8000")

    def handle(self, *args, **options):
        invitacion = Invitacion.objects.create(administrador=True)
        self.stdout.write(options["sitio"].rstrip("/") + reverse("alta", args=[invitacion.codigo]))
