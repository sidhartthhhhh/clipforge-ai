# ADR 0001: Modular monolith

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: One Django deployment with separately scaled task queues.

Alternatives and consequences: Microservices multiply deployment and transaction coordination costs; revisit only with independent ownership or isolation needs.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
