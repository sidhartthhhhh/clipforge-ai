# ADR 0011: Automated publishing safeguards

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: No publishing implementation in Phase 0. Future uploads require permission, OAuth, quotas, budget checks and reconciliation.

Alternatives and consequences: Blind retries can duplicate uploads. Ambiguous upload outcomes pause for reconciliation; kill switch defaults off for autopilot.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
