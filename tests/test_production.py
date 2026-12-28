import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUEST = """
import sys
import django
django.setup()
from django.test import Client
response = Client().get(sys.argv[1], HTTP_HOST="clips.example.com", **dict(
    item.split("=", 1) for item in sys.argv[2:]
))
print(response.status_code, response.get("Location", ""))
"""


def production_get(path, *headers, **environment):
    # Settings are process-global, so load the real production module in isolation.
    result = subprocess.run(
        [sys.executable, "-c", REQUEST, path, *headers],
        cwd=ROOT,
        env={
            **os.environ,
            "DJANGO_SETTINGS_MODULE": "config.settings.production",
            "DJANGO_SECRET_KEY": "test-only-" * 8,
            "DJANGO_ALLOWED_HOSTS": "clips.example.com",
            "DATABASE_URL": "postgresql://test:test@localhost:1/test",
            "REDIS_URL": "redis://localhost:1/0",
            **environment,
        },
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return result.stdout.strip()


def test_health_probe_is_not_redirected_to_https():
    assert production_get("/api/v1/health/live/") == "200"


def test_other_routes_redirect_to_https():
    assert production_get("/accounts/login/") == ("301 https://clips.example.com/accounts/login/")
