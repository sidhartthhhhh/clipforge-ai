# Product requirements

ClipForge AI will discover authorized gaming videos, verify reuse permission, ingest,
analyze highlights with multimodal models, rank candidates, produce vertical edits with
subtitles/commentary/branding, validate quality, schedule YouTube uploads and learn from analytics.
No manual gameplay, editing or eligible-upload work should be required in the final product.

Phase 0 establishes infrastructure and safe interfaces only. No discovery, OAuth, platform
downloads, real uploads, revenue collection, optimization or multi-tenancy are implemented.
Future game profiles: GTA 6, GTA 5, Minecraft, Fortnite, Red Dead Redemption 2 and user-configured
games. Profiles specify title aliases, event vocabulary, crop rules and quality thresholds;
no assumption about unreleased footage, private game APIs or undocumented capabilities.

Acceptance: live backend/frontend, healthy PostgreSQL/Redis, migrations, real queued task and
Beat execution, bounded synthetic media processing, storage safety, mock AI, tests, builds and
honest scan evidence. See the phase verification report for actual results.
