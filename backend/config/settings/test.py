"""Settings for the automated tests (pytest) and the OpenAPI schema export."""

from .base import *  # noqa: F403
from .base import Q_CLUSTER

# Not a secret: only used by tests, never by a deployed instance.
SECRET_KEY = "test-only-insecure-key"  # noqa: S105
FIELD_ENCRYPTION_KEY = "test-only-field-encryption-key"
FIELD_HMAC_KEY = "test-only-field-hmac-key"
DEBUG = False
ALLOWED_HOSTS = ["testserver", "localhost"]

# Fast hashing: tests create users, security does not matter here.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Background tasks run immediately, in the test process.
Q_CLUSTER = {**Q_CLUSTER, "sync": True}
