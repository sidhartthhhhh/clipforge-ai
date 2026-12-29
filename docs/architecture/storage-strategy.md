# Storage strategy

LocalStorage creates raw, temporary, audio, transcripts, clips, exports and thumbnails.
Relative keys are resolved within an application-owned root; absolute paths, traversal and
symlink escapes are rejected. Metadata includes file size and SHA-256. Writes are atomic
and quota checks serialized with a POSIX advisory lock. Temporary directories clean up on
normal completion and exceptions. Crashes may leave files; a future reconciler must remove
only expired unreferenced artifacts, never delete by an arbitrary user-supplied path.

Defaults: 10 GiB adapter limit and 512 MiB free-space reserve, configurable constructor
arguments. Media output is capped at 100 MiB and each media process at 40
seconds by default, below Celery's 50-second soft limit. Longer renders need both limits raised;
clip rendering uses its own limits of 840, 900 and 930 seconds.
The adapter is for a trusted single-host service account; hostile local writers can race
symlinks, and writes outside the adapter bypass accounting. Future concurrent render jobs
need filesystem quotas or reservation records before scaling beyond one worker.

Compose media is a named volume; native development uses ./storage. For actual mixed
native/container media jobs, explicitly choose a shared bind mount or S3-compatible adapter;
ingestion and rendering jobs use the Compose volume. Do not assume these two roots share data.

Future object storage implements the protocol with immutable keys, size/checksum metadata,
multipart upload reconciliation, lifecycle retention and signed short-lived access. Secrets
belong outside keys and logs. Database backups and media backup manifests must be tested
together; named volumes are persistence, not backups.
