# Deployment strategy

```mermaid
flowchart TB
  subgraph Mac[Local Apple Silicon host]
    Browser[Browser localhost:3000] --> Frontend[Next.js container]
    Browser --> API[Django localhost:8000]
    subgraph Compose[Compose network]
      API --> DB[PostgreSQL volume]
      API --> Redis[Redis volume]
      Beat[Beat singleton] --> Redis
      Redis --> Worker[Celery worker concurrency 1]
      Worker --> Media[Media volume]
    end
    Native[Optional native AI worker] -->|localhost:6380 override| Redis
    Native -->|localhost:5433 override| DB
  end
```

Default Compose exposes only frontend/backend on localhost. Native override additionally
binds DB/Redis ports to loopback. Never expose unauthenticated Redis to another host.
Health checks gate migrations and API startup; migration service must complete before
worker/Beat/API. Application containers are non-root. Images support ARM64; verification
must include actual pulls/builds. Local restart policies do not constitute high availability.

See [the launch guide](../operations/launch.md) for the single-server production stack.

Production needs TLS reverse proxy with body/rate limits, explicit hosts/origins, secret
injection, backups, monitoring, image digest promotion, private networking and shared object
storage. No cloud resources are provisioned. Do not trust forwarded TLS headers unless a
trusted proxy strips client-provided headers. Behind such a proxy, set
TRUST_PROXY_TLS_HEADER=true so forwarded HTTPS requests are not redirected in a loop. Only one Beat scheduler may run.
