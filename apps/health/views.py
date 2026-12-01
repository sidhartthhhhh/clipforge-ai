import psycopg
from django.conf import settings
from drf_spectacular.utils import extend_schema
from redis import Redis
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response

from config.celery import app


def dependencies():
    checks = {}
    try:
        db = settings.DATABASES["default"]
        with psycopg.connect(
            dbname=db["NAME"],
            user=db["USER"],
            password=db["PASSWORD"],
            host=db["HOST"],
            port=db["PORT"],
            connect_timeout=2,
            options="-c statement_timeout=2000",
        ) as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
                checks["database"] = cursor.fetchone() == (1,)
    except Exception:
        checks["database"] = False
    try:
        with Redis.from_url(
            settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2
        ) as client:
            checks["redis"] = bool(client.ping())
    except Exception:
        checks["redis"] = False
    return checks


@extend_schema(responses={200: dict})
@api_view(["GET"])
@permission_classes([AllowAny])
def live(request):
    return Response({"status": "alive"})


@extend_schema(responses={200: dict, 503: dict})
@api_view(["GET"])
@permission_classes([AllowAny])
def ready(request):
    ok = all(dependencies().values())
    return Response({"status": "ready" if ok else "unavailable"}, status=200 if ok else 503)


@extend_schema(responses={200: dict})
@api_view(["GET"])
@permission_classes([IsAdminUser])
def system_status(request):
    checks = dependencies()
    try:
        workers = app.control.inspect(timeout=1).ping() or {}
        worker_status = "online" if workers else "unavailable"
    except Exception:
        worker_status = "unknown"
    return Response(
        {"dependencies": checks, "workers": worker_status, "publishing": "not_implemented"}
    )
