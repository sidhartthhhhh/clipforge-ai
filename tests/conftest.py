import pytest
from rest_framework.test import APIClient

from apps.permissions.models import Creator, ReusePermission


@pytest.fixture
def staff(django_user_model):
    return django_user_model.objects.create_user("operator", password="test-only", is_staff=True)


@pytest.fixture
def api(staff):
    client = APIClient()
    client.force_authenticate(staff)
    return client


@pytest.fixture
def permission(db):
    return ReusePermission.objects.create(
        creator=Creator.objects.create(name="Synthetic Creator"),
        rights_holder="Synthetic Creator",
        evidence="Synthetic licence used only by tests",
        allows_derivatives=True,
    )
