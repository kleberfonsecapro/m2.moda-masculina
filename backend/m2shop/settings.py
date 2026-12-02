import sys
from pathlib import Path

from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=Csv())
CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', cast=Csv())

INSTALLED_APPS = [
    'admin_interface',
    'colorfield',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'catalog',
    'cart',
    'accounts.apps.AccountsConfig',
    'orders',
    'shipping',
    'management',
    'mobile',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'catalog.middleware.SecurityHeadersMiddleware',
    'mobile.middleware.DeviceRedirectMiddleware',
    'management.signals.CurrentUserMiddleware',
]

ROOT_URLCONF = 'm2shop.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR.parent / 'frontend' / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'cart.context_processors.cart',
                'catalog.context_processors.site_config',
                'catalog.context_processors.ticker',
            ],
        },
    },
]

WSGI_APPLICATION = 'm2shop.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': config('MYSQL_DATABASE', default='m2shop'),
        'USER': config('MYSQL_USER', default='m2shop'),
        'PASSWORD': config('MYSQL_PASSWORD'),
        'HOST': config('MYSQL_HOST', default='127.0.0.1'),
        'PORT': config('MYSQL_PORT', default='3306'),
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            'charset': 'utf8mb4',
        },
    }
}

if 'test' in sys.argv or 'test_coverage' in sys.argv:
    DATABASES['default'] = {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'pt-br'
TIME_ZONE = 'America/Sao_Paulo'
USE_I18N = True
USE_TZ = True

X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
CSRF_COOKIE_HTTPONLY = False
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_AGE = 86400
SESSION_COOKIE_SAMESITE = 'Lax'
SECURE_REFERRER_POLICY = 'same-origin'

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR.parent / 'frontend' / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.ManifestStaticFilesStorage',
    },
}

# Durante os testes o manifesto de static não existe (ninguém roda collectstatic
# antes de `manage.py test` em container limpo) e o ManifestStaticFilesStorage
# derruba os testes que renderizam template com "Missing staticfiles manifest
# entry" (D-030b). O storage simples lê os arquivos direto de STATICFILES_DIRS.
# Produção continua usando o manifesto: este bloco só vale para o runner de testes.
if 'test' in sys.argv or 'test_coverage' in sys.argv:
    STORAGES['staticfiles'] = {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    }

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'catalog:sales_login'
LOGIN_REDIRECT_URL = 'catalog:sales_page'
LOGOUT_REDIRECT_URL = 'catalog:product_list'
SITE_URL = config('SITE_URL', default='http://localhost:8080')

SESSION_ENGINE = 'django.contrib.sessions.backends.db'

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST', default='')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@m2moda.com.br')

# --- WhatsApp (notificação de novos pedidos ao vendedor) ---
# Número no formato DDI+DDD+número, apenas dígitos (ex.: 5565984167583).
WHATSAPP_SELLER_NUMBER = config('WHATSAPP_SELLER_NUMBER', default='5565984167583')
# Desliga o envio sem alterar código (útil em desenvolvimento/testes).
WHATSAPP_NOTIFY_ENABLED = config('WHATSAPP_NOTIFY_ENABLED', default=True, cast=bool)
# Webhook opcional (n8n/Zapier/WhatsApp Business API). Sem URL, só loga o wa.me.
WHATSAPP_WEBHOOK_URL = config('WHATSAPP_WEBHOOK_URL', default='')
WHATSAPP_WEBHOOK_TOKEN = config('WHATSAPP_WEBHOOK_TOKEN', default='')
WHATSAPP_WEBHOOK_TIMEOUT = config('WHATSAPP_WEBHOOK_TIMEOUT', default=5, cast=int)
# A URL wa.me contém dados do cliente (PII). Por padrão só é logada em DEBUG.
WHATSAPP_LOG_WA_URL = config('WHATSAPP_LOG_WA_URL', default=DEBUG, cast=bool)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'whatsapp': {
            'format': '%(asctime)s %(levelname)s %(name)s %(message)s',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'whatsapp',
        },
    },
    'loggers': {
        'whatsapp': {
            'handlers': ['console'],
            'level': config('WHATSAPP_LOG_LEVEL', default='INFO'),
            'propagate': False,
        },
    },
}

# O runner de testes força DEBUG=False. Com DEBUG=False no `.env` de produção
# (como deve ser), o bloco de segurança abaixo ligaria SECURE_SSL_REDIRECT e o
# test client — que fala http — receberia 301 em toda requisição, mascarando o
# resultado real da suíte. A suíte não deve depender do `.env` do host.
TESTING = 'test' in sys.argv or 'test_coverage' in sys.argv

if not DEBUG and not TESTING:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = True
    # O healthcheck do container fala HTTP puro com o gunicorn (127.0.0.1:8000).
    # Sem a isencao, o probe recebe 301 para https:// e o container fica
    # unhealthy em producao. O redirect externo continua a cargo do nginx.
    SECURE_REDIRECT_EXEMPT = [r'^healthz$']
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
