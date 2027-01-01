# Threat model

Assets: permission evidence, future OAuth tokens, raw footage, generated output, database,
API session and local host. Trust boundaries: browser/API, Redis/worker, subprocess/media,
model output/orchestrator and future platform upload. Only a trusted local operator exists.

| Threat | Current control | Residual / next step |
|---|---|---|
| Operational data exposure | Staff-only status/schema/docs; aggregate public health | Audit operator access |
| Secret leakage | Generated private .env, ignore rules, allowlisted structured logs | Add secret rotation and encrypted OAuth envelope storage |
| Path traversal | Canonical root validation, symlink escape tests | Root must not be writable by hostile users; filesystem isolation |
| Command injection | Fixed argument arrays, no shell, local protocols only | FFmpeg decoder vulnerabilities require patched sandboxed containers |
| Resource exhaustion | Timeouts, dimensions/duration bounds, size cap, worker concurrency, quota checks | Proxy request/rate limits and filesystem quotas before public deployment |
| Queue abuse | Private Redis, JSON serialization | Per-service ACLs/TLS before multi-host deployments |
| Prompt injection | No model tools or publishing; typed interface | Schema validation and least-privilege action authorization per future integration |
| Duplicate publishing | No uploader; design for reconciliation | Durable outbox, operation ledger and remote reconciliation tests |
| Supply chain | Lockfiles, CI audits/Gitleaks/Trivy | Review updates and promote immutable container digests |

Logs deliberately omit arbitrary messages and exception text because payloads/credentials
may appear there. Timestamps, event names, logger, level, exception class, traceback code
locations (file, line, function; never source text or values) and correlation ID remain.
Debugging should use controlled local reproduction, never turn on payload logging in production.

Production defaults disable debug, require explicit hosts and strong secret length, enforce
secure cookies/HTTPS/HSTS. No public deployment is authorized by Phase 0. Security scan
findings are reported, not ignored to turn CI green. Review SECURITY.md for disclosure.

## Evidence and attacker model

Reviewed locally against the working tree (not an independent security audit).
`config/urls.py` exposes health, session and login routes; everything else is staff-only. `apps/health/views.py`
enforces AllowAny on aggregate probes and IsAdminUser on system details; Django session
middleware owns authentication. A remote caller without a staff session can probe aggregate
availability but cannot read worker/dependency details.

Uploads (`POST /api/v1/sources/`) require a staff session and CSRF token, an eligible permission,
an allowlisted suffix and a bounded size. Client filenames never become paths. Rights are checked
at upload, clip request, render start and download. Failed logins are limited per address and
username; the counter needs Redis, and login fails closed when Redis is unavailable.

Source playback (`GET /api/v1/sources/{id}/video/`) requires a staff session and a validated
source, and rechecks the permission on every request. Range replies are limited to 4 MiB, so
one viewer cannot hold a server thread for a whole file. Responses are private and not cached.

Captions (`/api/v1/clips/{id}/captions/`) recheck the permission when requested, before
transcription and when rendered. Speech stays on the host: the model runs in a child process
with a deadline and downloads disabled. Transcripts and edits are untrusted text. They are
limited in length and number and drawn as images, so they never reach FFmpeg's filter syntax.

`packages/storage/local.py:LocalStorage.resolve/put` is a library boundary, not a network
API. Callers supply relative keys; application-owned filesystem permissions are a prerequisite.
An attacker who can already replace files as the service UID is not isolated from that service.
`packages/video/processing.py:VideoProcessor.run/render` passes fixed executable argument
arrays, limits runtime/output and restricts input protocols. A hostile decoder payload is a
future ingestion threat; synthetic Phase 0 input does not establish safe handling of every codec.

`compose.yaml` maps only API/UI ports; `infrastructure/compose.native.yaml` additionally
maps unauthenticated Redis to loopback. Local users may submit tasks through that broker;
this development mode assumes a trusted workstation. Redis transport cannot authorize
an arbitrary local user. `.env` supplies credentials to application services; frontend
receives only the public API origin. `frontend/lib/api.ts` sends session cookies to that origin.

Production settings do not configure a reverse proxy. Headers alone do not bound streamed
bodies: middleware rejects excessive declared lengths, Django bounds body parsing, and a
future ingress must cap total bytes/time and request rate. No public internet exposure was
verified or intended. Availability attacks against local services, filesystem races and
hostile decoder inputs remain scenarios rather than confirmed remotely exploitable findings.
