"""Deployment settings for the internal procurement server.

The development settings stay untouched; production runs with
``DJANGO_SETTINGS_MODULE=config.settings_prod``.
"""

from .settings import *  # noqa: F401,F403

DEBUG = False

ALLOWED_HOSTS = [
    "10.51.0.125",
    "pur-app",
    "localhost",
    "127.0.0.1",
]

CSRF_TRUSTED_ORIGINS = [
    "https://10.51.0.125",
    "http://10.51.0.125",
]

# nginx terminates TLS and forwards the original scheme.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

STATIC_ROOT = BASE_DIR / "staticfiles"
