# Development roadmap

1. Phase 0: foundation and reproducible local checks.
2. Phase 1: creator registry, source permissions, revocation and audit records; approved
   synthetic/licensed ingestion fixtures and immutable source checksum records.
3. Phase 2: transcription, scene detection, profile-driven ranking and manual evaluation.
4. Phase 3: rendering, subtitles, commentary, branding and objective quality gates.
5. Phase 4: OAuth, quota accounting, guarded uploads and reconciliation; opt-in autopilot.
6. Phase 5: analytics sync and measured optimization with budget boundaries.

Status: phase 1 and the manual part of phase 3 (operator-chosen clips) are implemented, with
transcription and editable captions for single clips on Apple Silicon. Transcription of whole
sources, automatic highlights, publishing and analytics are not.

Phase 1 prerequisites: review Phase 0 pending checks; approve data model and retention;
provide documented source licenses; select target platform APIs and inspect current terms;
define storage budget and operational owner. Do not enable uploads before the publishing
safeguards have integration tests and account-specific policy verification.
