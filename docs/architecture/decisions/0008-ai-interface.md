# ADR 0008: AI provider abstraction

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: Typed transcription protocol; mock provider is default for tests; MLX loads an explicitly provisioned local model.

Alternatives and consequences: Provider SDKs must not leak into orchestration. Gemini/Groq/gateway integration remains deferred until budgets and data policies are set.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
