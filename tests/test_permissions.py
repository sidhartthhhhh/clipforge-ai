from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.permissions.models import AuditEvent, ReusePermission

pytestmark = pytest.mark.django_db


def test_creator_and_permission_are_recorded_and_audited(api, staff):
    creator = api.post("/api/v1/creators/", {"name": "Creator"}, format="json")
    assert creator.status_code == 201
    created = api.post(
        "/api/v1/permissions/",
        {
            "creator": creator.json()["id"],
            "rights_holder": "Creator",
            "evidence": "Signed synthetic licence",
            "allows_derivatives": True,
        },
        format="json",
    )
    assert created.status_code == 201
    assert created.json()["denial_reason"] == ""
    events = AuditEvent.objects.values_list("action", "actor")
    assert set(events) == {("creator_created", staff.pk), ("reusepermission_created", staff.pk)}


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({}, ""),
        ({"allows_derivatives": False}, "derivatives_not_allowed"),
        ({"revoked_at": timezone.now()}, "permission_revoked"),
        ({"valid_from": timezone.now() + timedelta(days=1)}, "permission_not_started"),
        (
            {
                "valid_from": timezone.now() - timedelta(days=2),
                "expires_at": timezone.now() - timedelta(days=1),
            },
            "permission_expired",
        ),
    ],
)
def test_eligibility_fails_closed(permission, changes, reason):
    for name, value in changes.items():
        setattr(permission, name, value)
    assert permission.denial_reason() == reason


def test_derivatives_default_to_denied():
    assert ReusePermission().denial_reason() == "derivatives_not_allowed"


def test_revocation_is_idempotent_and_keeps_first_reason(api, permission):
    url = f"/api/v1/permissions/{permission.pk}/revoke/"
    assert api.post(url, {}, format="json").status_code == 400
    assert api.post(url, {"reason": "Withdrawn"}, format="json").status_code == 200
    again = api.post(url, {"reason": "Other"}, format="json").json()
    assert again["revocation_reason"] == "Withdrawn"
    assert again["denial_reason"] == "permission_revoked"
    assert AuditEvent.objects.filter(action="permission_revoked").count() == 1


@pytest.mark.parametrize("identifier", ["not-a-uuid", "00000000-0000-0000-0000-000000000000"])
def test_revoking_an_unknown_permission_is_not_found(api, identifier):
    response = api.post(f"/api/v1/permissions/{identifier}/revoke/", {"reason": "x"}, format="json")
    assert response.status_code == 404


def test_permission_terms_cannot_be_edited_or_deleted(api, permission):
    url = f"/api/v1/permissions/{permission.pk}/"
    assert api.patch(url, {"allows_commercial_use": True}, format="json").status_code == 405
    assert api.delete(url).status_code == 405


def test_expiry_must_follow_start(api, permission):
    response = api.post(
        "/api/v1/permissions/",
        {
            "creator": str(permission.creator_id),
            "rights_holder": "x",
            "evidence": "x",
            "expires_at": "2001-01-01T00:00:00Z",
        },
        format="json",
    )
    assert response.status_code == 400
    assert "expires_at" in response.json()["error"]["details"]


def test_audit_events_are_append_only(api, permission):
    api.post(f"/api/v1/permissions/{permission.pk}/revoke/", {"reason": "x"}, format="json")
    event = AuditEvent.objects.get()
    with pytest.raises(TypeError):
        event.save()
    with pytest.raises(TypeError):
        event.delete()
    assert api.get("/api/v1/audit/").json()["results"][0]["actor"] == "operator"


@pytest.mark.parametrize("path", ["creators", "permissions", "audit"])
def test_staff_only(path, django_user_model):
    client = APIClient()
    assert client.get(f"/api/v1/{path}/").status_code == 403
    client.force_authenticate(django_user_model.objects.create_user("viewer"))
    assert client.get(f"/api/v1/{path}/").status_code == 403
