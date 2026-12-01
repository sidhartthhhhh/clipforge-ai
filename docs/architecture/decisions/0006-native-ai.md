# ADR 0006: Native Apple Silicon AI worker

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: Optional native MLX transcription worker consumes only the AI queue.

Alternatives and consequences: Linux Docker on macOS has no Metal acceleration. Whisper.cpp is an alternative; model size and licensing require explicit selection.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
