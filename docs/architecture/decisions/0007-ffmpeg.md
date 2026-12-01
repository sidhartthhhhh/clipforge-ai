# ADR 0007: FFmpeg rendering

Status: accepted for Phase 0, 2026-12-01.

Context: a personal local-first gaming content platform with an 8 GiB Apple Silicon host.

Decision: Use FFmpeg/FFprobe through validated argument lists, deadlines and output limits.

Alternatives and consequences: MoviePy adds overhead and hides process control. Processing untrusted media eventually requires stricter sandboxing and filesystem quotas.

Review trigger: measured operational constraints or requirements beyond the Phase 0 boundary.
