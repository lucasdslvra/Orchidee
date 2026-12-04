"""Production and staging settings: the API runs behind Caddy, which terminates HTTPS."""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import env

SECRET_KEY = env.str("DJANGO_SECRET_KEY")
if SECRET_KEY.startswith("change-me"):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY still holds the placeholder from .env.example.")

FIELD_ENCRYPTION_KEY = env.str("DJANGO_FIELD_ENCRYPTION_KEY")
FIELD_HMAC_KEY = env.str("DJANGO_FIELD_HMAC_KEY")
for name, value in [
    ("DJANGO_FIELD_ENCRYPTION_KEY", FIELD_ENCRYPTION_KEY),
    ("DJANGO_FIELD_HMAC_KEY", FIELD_HMAC_KEY),
]:
    if value.startswith("change-me"):
        raise ImproperlyConfigured(f"{name} still holds the placeholder from .env.example.")
# Une seule clé pour les deux usages : sa fuite exposerait à la fois les données et les empreintes.
if FIELD_ENCRYPTION_KEY == FIELD_HMAC_KEY:
    raise ImproperlyConfigured("DJANGO_FIELD_ENCRYPTION_KEY and DJANGO_FIELD_HMAC_KEY must differ.")

# Never read from the environment: debug pages would expose personal data.
DEBUG = False

ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS")

# Caddy forwards the original scheme; only trust this header because the API is
# reachable through Caddy alone.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
# Internal probes call the health route over plain HTTP, without going through Caddy.
SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$"]

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SECURE_HSTS_SECONDS = env.int("DJANGO_SECURE_HSTS_SECONDS", default=31_536_000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool("DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", default=False)
SECURE_HSTS_PRELOAD = False

# Deliberate choices (docs/decisions/0001-socle-technique.md): preloading is hard to undo
# and must be decided with the domain owner; subdomains are covered once all use HTTPS.
SILENCED_SYSTEM_CHECKS = ["security.W021"]
if not SECURE_HSTS_INCLUDE_SUBDOMAINS:
    SILENCED_SYSTEM_CHECKS.append("security.W005")
