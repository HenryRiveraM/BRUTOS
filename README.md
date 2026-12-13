# Bruto FC

Web móvil del club con portada pública y vestuario privado. Django sirve las páginas, las sesiones y los formularios. PostgreSQL almacena los datos cuando la web se publica. Para arrancar en una computadora sin servicios externos, se usa SQLite si no se configura `DATABASE_URL`.

## Abrir en local

Con Python 3.12 desde la carpeta del proyecto:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py invitar_admin
python manage.py runserver 127.0.0.1:8000
```

Abre [la portada local](http://127.0.0.1:8000). El comando de invitación entrega un enlace personal válido durante siete días y para un solo registro. Ábrelo para elegir tu usuario y contraseña de administrador. Puedes volver a entrar desde **Vestuario**. El servidor debe estar en ejecución. Las cuentas de la prueba local pertenecen a la base local.

## Organizar el primer partido

1. En **Administrar**, crea invitaciones individuales y comparte el enlace, código o QR con cada jugador. Cada uno podrá elegir apodo y posición, y añadir foto y dorsal desde **Mi ficha**.
2. Crea la jornada con rival, cancha, hora y formato (5, 7, 8 u 11). En **Formularios** pulsa **Iniciar** junto a la convocatoria o las alineaciones. Pulsa **Cerrar** para dejar de recibir respuestas. Ambas cierran como máximo al empezar el partido.
3. En la jornada cada jugador confirma asistencia y guarda su formación con un arquero, titulares distintos y un capitán. Puede modificarla hasta el cierre.
4. Después del partido, guarda el acta con marcador, participantes, goles y asistencias. Pulsa **Iniciar** en Votación y **Cerrar** cuando termine. Todo el plantel puede puntuar a los compañeros que jugaron del 1 al 10 y elegir al **Bruto del Día**.
5. **Publicar jornada** cierra los formularios y muestra resultado, puntos y premios. El acta admite correcciones de goles y asistencias. Desde el primer voto se conserva la lista de participantes para que las votaciones sigan siendo válidas.
6. En cada jornada el plantel puede comentar, reaccionar y compartir fotos. Se admiten 20 fotos por partido de hasta 4 MB cada una. Se reducen a WebP y quedan en la base de datos, accesibles con sesión. El autor o un administrador puede quitar una foto.

## Puntuación

El Bruto del Día se decide por nominaciones. En empate gana la mejor media publicada, y si sigue el empate se comparte el premio. Una media requiere tres notas de compañeros distintos. Sin nominaciones el premio queda vacante.

Los puntos en cancha son 1 por participar, 3 por gol, 2 por asistencia y 3 por el premio, más la media publicada redondeada al entero más cercano. La alineación suma los puntos de sus titulares y cuenta dos veces los de su capitán. La web calcula fichas y rankings desde las jornadas publicadas.

## Publicar sin contratar un plan

El archivo `render.yaml` define un único servicio web gratuito en Render. La base PostgreSQL puede estar en Neon Free. Usa el subdominio incluido de Render y cuentas gratuitas sin método de pago. Fíjate en el plan elegido al confirmar. Si el proveedor exige añadir una tarjeta, detén el alta para mantener la condición de cero cobros.

1. Crea un proyecto **Free** en Neon y copia la cadena de conexión de PostgreSQL con SSL. Guárdala como un secreto.
2. En un espacio gratuito de Render, crea un **Blueprint**, selecciona el repositorio y la rama que incluye `render.yaml`. Introduce la cadena de Neon como `DATABASE_URL`. El Blueprint genera `SECRET_KEY`. La instalación prepara los archivos estáticos y el arranque aplica las migraciones.
3. Abre el subdominio HTTPS asignado. Para crear al primer administrador en la base publicada, ejecuta en tu computadora los comandos siguientes desde el entorno virtual. Cuando se te pida, pega la misma cadena de Neon. El comando de Python oculta la entrada. Sustituye la URL de ejemplo por el dominio real.

   ```sh
   export DATABASE_URL="$(python -c 'from getpass import getpass; print(getpass("Conexión privada de Neon: "))')"
   python manage.py invitar_admin --sitio https://TU-SITIO.onrender.com
   unset DATABASE_URL
   ```

4. Usa ese enlace en privado. Registra la cuenta, crea una invitación de jugador y prueba entrar desde un segundo navegador. El despliegue automático está desactivado en la configuración propuesta. Para publicar futuros cambios usa **Manual Deploy** en Render.

Render puede dormir el servicio tras 15 minutos sin visitas. El primer acceso después tarda más. Al agotar cuotas, un espacio de Render sin método de pago puede suspenderse o dejar de compilar hasta el siguiente período. El plan Free de Neon también limita cómputo, tráfico y almacenamiento. El álbum comparte la cuota con el resto de los datos. Consulta las condiciones antes de publicar. [Límites de Render](https://render.com/docs/free) · [Plan gratuito de Neon](https://neon.com/pricing).

Las fotos persisten en PostgreSQL aunque Render reinicie el proceso. Guarda copias periódicas de la base con las herramientas de PostgreSQL, incluido el álbum. Las contraseñas de los jugadores se almacenan como hashes. Un operador con acceso a la base puede vincular autor y voto para mantenimiento; el equipo solo ve resultados agregados en la web.

## Verificación

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Las pruebas crean una base de pruebas temporal. Para ejecutarlas con PostgreSQL usa una instancia de desarrollo cuyo usuario pueda crear bases. Para restablecer manualmente la contraseña de una cuenta propia, un operador autorizado puede ejecutar `python manage.py changepassword USUARIO` conectado a la base correspondiente.

## Publicar en Vercel Hobby

1. Crea una base **Neon Free** y guarda su cadena PostgreSQL con SSL. Usa un proyecto Vercel **Hobby** para el sitio personal del club y su subdominio incluido.
2. En Vercel, importa `HenryRiveraM/BRUTOS`. En **Settings → Environments → Production**, selecciona `vestuario-web` como rama de producción. Usa la raíz del repositorio y la detección automática de Django.
3. Añade `DATABASE_URL` y `SECRET_KEY` al entorno Production. Genera el secreto con `python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'`. Mantén estos valores fuera del repositorio. Para pruebas de Vercel Preview usa otra base.
4. Antes de abrir el sitio, aplica las migraciones desde tu entorno virtual local. El primer comando pide la conexión privada de Neon sin mostrarla. Sustituye el dominio de ejemplo por el asignado por Vercel.

   ```sh
   export DATABASE_URL="$(python -c 'from getpass import getpass; print(getpass("Conexión privada de Neon: "))')"
   python manage.py migrate
   python manage.py invitar_admin --sitio https://TU-SITIO.vercel.app
   unset DATABASE_URL
   ```

5. Publica en Vercel y abre en privado el enlace generado. Elige `admin` como usuario de administración y usa una contraseña nueva. Para jugar, crea otra cuenta con una invitación normal del panel. Las migraciones futuras también se aplican antes de publicar cambios de esquema.

Vercel detecta `manage.py` y el punto de entrada WSGI. Los archivos estáticos se preparan con `collectstatic`. Las fotos privadas se guardan en Neon y el formulario limita su tamaño a 4 MB para ajustarse al límite de Vercel. [Django en Vercel](https://vercel.com/templates/python/django-hello-world) · [Límites de Functions](https://vercel.com/docs/functions/limitations).
