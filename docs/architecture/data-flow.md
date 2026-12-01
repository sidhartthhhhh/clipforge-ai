# Data flow

```mermaid
flowchart TD
  Source[Future discovery candidates] --> Permission[Permission evidence and policy check]
  Permission -->|verified| Ingest[Authorized ingest]
  Permission -->|unknown or denied| Skip[Skip with audit reason]
  Ingest --> Hash[Checksum and immutable source record]
  Hash --> Analysis[Transcription / scenes / multimodal ranking]
  Analysis --> Render[FFmpeg clips / subtitles / commentary]
  Render --> QC[Quality and eligibility revalidation]
  QC --> Publish[Guarded upload and reconciliation]
  Publish --> Analytics[Analytics sync and evaluation]
```

Only synthetic media processing and mock transcription exist now. Future queues carry
record IDs, operation keys and correlation IDs, not arbitrary executable commands or
OAuth credentials. Untrusted text is data, never privileged tool instructions.
