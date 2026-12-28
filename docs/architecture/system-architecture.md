# System architecture

A modular Django monolith owns API contracts, authorization and future workflow state.
PostgreSQL owns durable state. Redis transports tasks and short-lived observations.
Workers scale by queue; native Metal inference stays outside Docker on macOS.

```mermaid
flowchart LR
  Browser[Next.js dashboard] --> API[Django REST API]
  API --> PG[(PostgreSQL)]
  API --> Redis[(Redis)]
  Beat[Singleton Celery Beat] --> Redis
  Redis --> Worker[Container worker: default / ingestion / rendering / publishing]
  Redis --> Native[Native Apple Silicon AI worker]
  Worker --> Disk[(Local media storage)]
  Native --> Disk
  Worker --> PG
```

Implemented apps: core, health, automation, permissions, ingestion, rendering. Shared packages: configuration, logging,
storage, video, AI. See ADRs for alternatives and trade-offs. Future worker topology must
avoid two different hosts interpreting the same local path differently; use object keys.
Detailed health/schema/docs require Django staff session authentication. Operators sign in at
/accounts/login/.
Public endpoints reveal only aggregate readiness and liveness.
