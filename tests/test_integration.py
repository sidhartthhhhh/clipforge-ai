import pytest
from django.db import connection

from apps.health.views import dependencies


@pytest.mark.integration
@pytest.mark.django_db
def test_postgres_and_redis():
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        assert cursor.fetchone() == (1,)
    assert dependencies() == {"database": True, "redis": True}
