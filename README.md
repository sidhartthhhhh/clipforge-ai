# ClipForge AI

A self-hosted studio for turning **authorized** gameplay footage into vertical clips. Record a
creator's permission, upload their video, choose a moment, add captions, and download a
1080x1920 clip.

Automatic captions need the optional speech model on an Apple Silicon Mac; see
[workers](workers/README.md). They are not available in the Docker setup.

Not implemented: automatic highlight detection, content discovery, OAuth and publishing. Clips are downloaded and posted by hand.

Django 5.2 LTS + DRF → PostgreSQL / Redis → Celery queues, with a Next.js dashboard.
Native Apple Silicon inference stays separate from Linux containers. See
[architecture](docs/architecture/system-architecture.md), [ADRs](docs/architecture/decisions)
and [verification](docs/phases/phase-0-verification.md).

![ClipForge AI: three vertical clips made from sample footage](docs/images/cover.jpg)

## Screenshots

**Clip preview:** a finished vertical clip, ready to download.

![A finished clip playing in the clip studio](docs/images/clip-preview.jpg)

| Clip studio | Source library |
| --- | --- |
| ![Form for creating a clip, with finished clips below](docs/images/clip-studio.jpg) | ![Creators, permissions and uploaded videos](docs/images/source-library.jpg) |

[Watch a sample clip](docs/images/sample-clip.mp4) produced by the app. The screenshots and clip use
original generated footage, not real gameplay.

## Prerequisites and installation

Python 3.12, uv, Node 22.23.1+, npm, Docker Desktop with ARM64 support on Apple Silicon,
and native FFmpeg/FFprobe. An 8 GiB host works with conservative concurrency; image builds
may compete for memory. Install missing global tools explicitly yourself; setup does not.

From this repository directory:

```sh
make setup
make up
make status
make smoke
```

Setup preserves existing .env, generates random local secrets if absent, installs exactly
locked Python/frontend dependencies, and downloads no AI models. Compose builds services,
runs migrations, then starts API/worker/Beat/frontend. Open http://localhost:3000 and
http://localhost:8000/api/v1/health/live/ . Readiness is /api/v1/health/ready/ .
Operational status at /api/v1/system/status/ and /api/schema/, /api/docs/ require a staff
session. Create an operator with `docker compose exec backend python manage.py createsuperuser`,
then sign in at http://localhost:8000/accounts/login/ using the same hostname as the
dashboard. Credentialed API requests reuse that staff session. Logout requires a CSRF-protected
POST to /accounts/logout/. The dashboard shows operational data as restricted until login.

## Production

Follow the [launch guide](docs/operations/launch.md) for a single server with automatic HTTPS.

## Native development

```sh
make native-services
uv run python manage.py migrate
uv run python manage.py runserver 127.0.0.1:8000
# another terminal
cd frontend && npm run dev
```

Stop Compose API/frontend before binding the same ports natively. Native DB/Redis ports
are localhost:5433/6380. Default Compose exposes neither database nor broker.
For automatic captions, see
[workers](workers/README.md). No automatic model downloads or paid API calls.

## Commands and tests

| Command | Purpose |
|---|---|
| make up / down / restart | Build/start, stop (preserve volumes), restart services |
| make logs / status | Service logs and health |
| make migrate | Run database migrations |
| make test | Unit, authentication and synthetic media tests; native DB required |
| make integration | Actual PostgreSQL/Redis test; native services required |
| make lint / format / typecheck | Python and frontend checks |
| make check | Quality, unit/media tests and production frontend build |
| make smoke | Actual queued execution, retry, failure and fresh Beat heartbeat |
| scripts/smoke_studio.py | Whole clip workflow over HTTP; disposable data only |
| scripts/backup.sh / restore.sh | Back up or restore the database and media |
| make security | Dependency audits; findings fail the command |

CI adds Docker builds, Compose smoke, Gitleaks and Trivy with report artifacts. Hosted CI
is not verified until an authorized push triggers it. Unit tests mock external services;
authentication tests require PostgreSQL. Run `make native-services` before `make test` or
`make check`. Integration uses PostgreSQL/Redis; media tests generate their own footage.
No real gameplay is used.

## Configuration and security

Copy values from .env.example only through setup or your private secret manager. Never
commit .env, generated media or models. Production settings require explicit external
hosts, strong secret length and HTTPS/secure cookies. A TLS reverse proxy, ingress body/rate
limits, backups and deployment-specific secrets are required before public hosting.
Untrusted media is processed with bounded subprocesses, never shell commands. Application
logs omit arbitrary payloads and secrets. Storage assumes an application-owned root.
See [threat model](docs/security/threat-model.md) and [SECURITY](SECURITY.md).

## Troubleshooting and limitations

Docker socket permission errors require Docker Desktop access. Port conflicts can be
resolved with BACKEND_PORT/FRONTEND_PORT and a matching NEXT_PUBLIC_API_URL; rebuild frontend
when the public API URL changes. Also update CORS_ALLOWED_ORIGINS and CSRF_TRUSTED_ORIGINS
if frontend origin changes. Do not expose Redis publicly. Readiness 503 means a DB or
Redis check failed; liveness stays independent. Use `docker compose logs --tail=100`.

Compose media volume and native ./storage are separate; future mixed media workers must
use an explicit shared bind mount or object storage. Adapter quotas do not replace OS
quotas. One Beat instance only. Native solo workers need external process supervision for
hard inference deadlines. SSE/WebSocket live updates are deferred; dashboard polls every
30 seconds. No fabricated content metrics are displayed.

[Roadmap](docs/architecture/development-roadmap.md) lists what is done and what is next. [Compliance](docs/architecture/content-compliance.md) and
[publishing design](docs/architecture/automation-design.md) must guide later work.
