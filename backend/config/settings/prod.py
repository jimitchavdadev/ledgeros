import os
from django.core.exceptions import ImproperlyConfigured
from .base import *  # noqa: F401, F403

_raw_secret = os.getenv("DJANGO_SECRET_KEY", "").strip()
if len(_raw_secret) < 32 or "dev-only" in _raw_secret or "change-me" in _raw_secret:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY (>=32 chars, non-default) is required in production."
    )
SECRET_KEY = _raw_secret

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
