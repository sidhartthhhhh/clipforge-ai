# ADR 0003: PostgreSQL

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: PostgreSQL is the system of record, including Beat schedules.

Alternatives and consequences: SQLite is convenient but does not represent concurrent production transactions. No SQLite test substitution.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
