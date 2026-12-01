# ADR 0010: Idempotent pipeline execution

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: At-least-once tasks, immutable input checksums and future unique operation keys plus transactional state changes.

Alternatives and consequences: Exactly-once external effects cannot be promised. Current demonstration tasks have no durable business side effects; heartbeat overwrites a TTL key.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
