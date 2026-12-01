# ADR 0004: Celery and Redis

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: Celery uses JSON-only Redis transport, bounded tasks, backoff and jitter; Beat runs as a singleton.

Alternatives and consequences: RQ is simpler but less capable in routing/scheduling. Redis is not the durable business ledger; queued events need a future transactional outbox.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
