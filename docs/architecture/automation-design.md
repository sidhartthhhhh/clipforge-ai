# Automation design

```mermaid
stateDiagram-v2
  [*] --> DISCOVERED
  DISCOVERED --> ELIGIBILITY_CHECK
  ELIGIBILITY_CHECK --> ELIGIBLE: verified permission
  ELIGIBILITY_CHECK --> SKIPPED: unverified / prohibited
  ELIGIBLE --> INGESTING
  INGESTING --> INGESTED
  INGESTED --> ANALYZING
  ANALYZING --> HIGHLIGHTS_GENERATED
  HIGHLIGHTS_GENERATED --> RENDERING
  RENDERING --> QUALITY_CHECK
  QUALITY_CHECK --> READY_TO_PUBLISH: passed
  QUALITY_CHECK --> QUARANTINED: unsafe / invalid
  READY_TO_PUBLISH --> SCHEDULED
  SCHEDULED --> UPLOADING: guards pass
  UPLOADING --> PUBLISHED: remote ID confirmed
  PUBLISHED --> ANALYTICS_SYNCED
  INGESTING --> RETRY_PENDING: transient
  RETRY_PENDING --> INGESTING: bounded retry
  RETRY_PENDING --> FAILED: exhausted
  SCHEDULED --> BLOCKED: permission / budget / kill switch
  BLOCKED --> ELIGIBILITY_CHECK: reviewed resolution
  DISCOVERED --> CANCELLED
```

The diagram shows the happy path and representative alternatives. All pre-publication
active states may enter CANCELLED by an authorized operator. Permission failure moves
unstarted work to SKIPPED and previously processed work to QUARANTINED. Retryable ingest,
analysis, render and analytics stages enter RETRY_PENDING with an explicit resume state;
only that state may be resumed. Permanent validation failures never retry. Upload timeouts
are BLOCKED for reconciliation, never blindly retried. FAILED needs explicit new operation
or reviewed recovery, preserving attempt history. Published content is not silently cancelled.

Future database transitions use row locks/conditional updates, version checks and unique
(source checksum, stage, configuration version) operation keys. Commit the stage and an
outbox event together. A dispatcher may deliver more than once; workers verify committed
outputs before doing work. Use leases and a recovery sweeper for expired attempts. Late
acknowledgement does not guarantee exactly-once effects or automatic crash recovery.

Autopilot remains disabled in Phase 0. Future safeguards: global kill switch, daily upload
cap, monthly spending cap, quota tracking, OAuth scopes, publishing windows, fresh reuse
permission, duplicate fingerprint and remote upload reconciliation, and automatic pause on
repeated failures. Reserve quota/budget atomically before work; reconcile actual costs.

YouTube policy verification on 2026-12-01: current official videos.insert and audit guide
say unverified projects are no longer categorically limited to private uploads. Older
references describe a post-2020 private-only restriction and audit requirement. Treat
project/account eligibility and applicable audits as unresolved until rechecked at upload
implementation; explicitly set privacy and verify the resulting remote state.
Sources: https://developers.google.com/youtube/data/reference/rest/v3/videos/insert and
https://developers.google.com/youtube/data/guides/quota_and_compliance_audits .

Phase 0 only implements harmless demo tasks and a 30-second Redis TTL heartbeat.
Three retries, exponential backoff/jitter, soft 50s/hard 60s limits, prefetch 1. Future
media/AI queues need stage-specific limits. Run one Beat instance. No real uploads occur.
