from .directo import directo
from django.contrib.auth.views import LogoutView, PasswordResetConfirmView
from . import aplicacion as app
from django.urls import path
from . import views as v
from .fantasy import fantasy
from .avanzadas import estadisticas

from .seguridad import Restablecer, seguridad

urlpatterns = [
    path("vestuario/partido/<int:pk>/", directo, name="directo"),
    path("vestuario/notificaciones/", app.notificaciones, name="notificaciones"),
    path("vestuario/seguridad/", seguridad, name="seguridad"),
    path("manifest.webmanifest", v.publico, {"archivo": "manifest.webmanifest"}),
    path("sw.js", v.publico, {"archivo": "sw.js"}),
    path("vestuario/app/", app.app, name="app"),
    path("vestuario/app/suscribir/", app.suscribir, name="suscribir"),
    path("avisos/programados/", app.programados),
    path("vestuario/gestion/recuperar/", app.recuperar, name="recuperar"),
    path("entrar/recuperar/<uidb64>/<token>/", PasswordResetConfirmView.as_view(
        form_class=Restablecer, template_name="restablecer.html", success_url="/entrar/?restablecida=1"), name="restablecer"),
    path("vestuario/estadisticas/", estadisticas, name="estadisticas"),
    path("vestuario/fantasy/", fantasy, name="fantasy"),
    path("", v.publico, {"archivo": "index.html"}, name="club"),
    path("club.js", v.publico, {"archivo": "club.js"}),
    path("estilos.css", v.publico, {"archivo": "estilos.css"}),
    path("entrar/", v.Ingreso.as_view(), name="entrar"),
    path("salir/", LogoutView.as_view(), name="salir"),
    path("unirse/", v.codigo_invitacion, name="codigo"),
    path("unirse/<uuid:codigo>/", v.alta, name="alta"),
    path("vestuario/", v.inicio, name="vestuario"),
    path("vestuario/jornadas/", v.jornadas, name="jornadas"),
    path("vestuario/jornada/<int:pk>/", v.jornada, name="jornada"),
    path("vestuario/jornada/<int:pk>/alineacion/nueva/", v.alineacion_real, name="nueva_real"),
    path("vestuario/jornada/<int:pk>/alineacion/<int:esquema_id>/", v.alineacion_real, name="real"),
    path("vestuario/jornada/<int:pk>/<slug:tipo>/", v.accion, name="accion"),
    path("vestuario/pizarra/", v.pizarra, name="pizarra"),
    path("vestuario/clasificacion/", v.camino, name="camino"),
    path("vestuario/plantel/<int:pk>/<str:tipo>/", v.foto_plantel, name="foto_plantel"),
    path("vestuario/gestion/fotos/", v.subir_plantel, name="subir_plantel"),
    path("vestuario/plantel/", v.plantel, name="plantel"),
    path("vestuario/ranking/", v.ranking, name="ranking"),
    path("vestuario/ficha/<int:pk>/", v.ficha, name="ficha"),
    path("vestuario/perfil/", v.perfil, name="perfil"),
    path("vestuario/retrato/<int:pk>/", v.retrato, name="retrato"),
    path("vestuario/foto/<int:pk>/", v.foto, name="foto"),
    path("vestuario/gestion/", v.gestion, name="gestion"),
    path("vestuario/gestion/invitar/", v.invitar, name="invitar"),
    path("vestuario/gestion/qr/<uuid:codigo>/", v.qr, name="qr"),
    path("vestuario/gestion/<int:pk>/eliminar/", v.eliminar_jornada, name="eliminar_jornada"),
    path("vestuario/gestion/<int:pk>/", v.acta, name="acta"),
]
