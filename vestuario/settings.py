import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
PRODUCTION = os.environ.get("BRUTO_PRODUCTION") == "1" or bool(os.environ.get("RENDER") or os.environ.get("VERCEL"))
DEBUG = not PRODUCTION
SECRET_KEY = os.environ.get("SECRET_KEY")
if PRODUCTION and (not SECRET_KEY or not os.environ.get("DATABASE_URL")):
    raise ImproperlyConfigured("Configura SECRET_KEY y DATABASE_URL para producción.")
if not SECRET_KEY:
    local_dir = BASE_DIR / ".local"
    local_dir.mkdir(exist_ok=True, mode=0o700)
    key_file = local_dir / "secret"
    try:
        with key_file.open("x") as key:
            key_file.chmod(0o600)
            key.write(get_random_secret_key())
    except FileExistsError:
        pass
    SECRET_KEY = key_file.read_text()
ALLOWED_HOSTS = [h for h in [os.getenv("RENDER_EXTERNAL_HOSTNAME"), os.getenv("VERCEL_URL"), os.getenv("VERCEL_PROJECT_PRODUCTION_URL"), os.getenv("VERCEL_BRANCH_URL"), *os.getenv("BRUTO_HOSTS", "").split(",")] if h]
if DEBUG:
    ALLOWED_HOSTS += ["localhost", "127.0.0.1", "[::1]"]
ROOT_URLCONF = "vestuario.urls"
WSGI_APPLICATION = "vestuario.wsgi.application"
INSTALLED_APPS = ["django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions",
                  "django.contrib.messages", "django.contrib.staticfiles", "vestuario"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware",
              "vestuario.middleware.PaginasPrivadas", "django.contrib.sessions.middleware.SessionMiddleware", "django.middleware.common.CommonMiddleware",
              "django.middleware.csrf.CsrfViewMiddleware", "django.contrib.auth.middleware.AuthenticationMiddleware",
              "django.contrib.messages.middleware.MessageMiddleware", "django.middleware.clickjacking.XFrameOptionsMiddleware"]
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True,
              "OPTIONS": {"context_processors": ["django.template.context_processors.request",
                         "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages"]}}]
if os.getenv("DATABASE_URL"):
    DATABASES = {"default": dj_database_url.config(conn_max_age=0)}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / ".local" / "brutos.sqlite3",
                             "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 12}}}
AUTH_USER_MODEL = "vestuario.Jugador"
AUTH_PASSWORD_VALIDATORS = [{"NAME": "django.contrib.auth.password_validation." + name} for name in
    ["UserAttributeSimilarityValidator", "MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator"]]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "es"
TIME_ZONE = "America/La_Paz"
USE_TZ = True
STATIC_URL = "/assets/"
STATICFILES_DIRS = [BASE_DIR / "assets"]
STATIC_ROOT = BASE_DIR / "static-build"
LOGIN_URL = "/entrar/"
LOGIN_REDIRECT_URL = "/vestuario/"
LOGOUT_REDIRECT_URL = "/"
if PRODUCTION:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = False
SECURE_REFERRER_POLICY = "same-origin"

PASSWORD_RESET_TIMEOUT = 1800

SESSION_COOKIE_HTTPONLY = CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 7
DATA_UPLOAD_MAX_NUMBER_FIELDS = 600
DATA_UPLOAD_MAX_NUMBER_FILES = 1
DATA_UPLOAD_MAX_MEMORY_SIZE = 512 * 1024
AUTH_PASSWORD_VALIDATORS[1]["OPTIONS"] = {"min_length": 15}
