# ADR 0005: Local-first infrastructure

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: Compose with local persistent volumes and localhost interfaces.

Alternatives and consequences: Managed cloud services reduce maintenance but introduce recurring cost; Kubernetes is out of scope.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
