# ADR 0002: Django backend

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: Django 5.2 LTS with DRF and drf-spectacular on Python 3.12.

Alternatives and consequences: FastAPI is leaner for APIs but adds choices for admin, ORM and migrations. Use Django security updates throughout LTS.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
