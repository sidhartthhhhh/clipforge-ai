import os
from pathlib import Path

import environ

environ.Env.read_env(Path(__file__).resolve().parents[2] / ".env", overwrite=False)

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-" * 8)
os.environ.setdefault("DATABASE_URL", "postgresql://clipforge:test@localhost:5432/clipforge")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
from .base import *  # noqa: E402,F403

ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = False
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
