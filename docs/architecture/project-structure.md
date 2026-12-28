# Project structure

| Path | Responsibility |
|---|---|
| apps/core | Consistent errors |
| apps/health | Liveness, readiness, protected status |
| apps/automation | Shared task base class and demonstration tasks |
| apps/permissions | Creators, reuse permissions, revocation and audit history |
| apps/ingestion | Source uploads, validation and recovery |
| apps/rendering | Clip requests, background rendering and downloads |
| config | Settings, URL routing, WSGI, Celery |
| packages | Configuration, logging, storage, video, AI protocols |
| frontend | Next.js responsive dashboard and typed API client |
| workers | Native AI setup instructions |
| infrastructure | Dockerfiles and native port override |
| storage | Ignored local working media |
| scripts | Environment setup and real service smoke checks |
| tests | Unit, PostgreSQL/Redis integration and synthetic media checks |
| .github/workflows | Quality, integration, images, smoke and security |
| docs | Architecture decisions, security and phase evidence |

Future modules are analysis, publishing, analytics and game profiles. Add each only when its model and use case are implemented.
