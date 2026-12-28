# Changelog

## Phase 0.2 hardening — unreleased

- Upgrade Django to 5.2.20, resolving seven published advisories.
- Log unhandled API exceptions, preserve error headers and return validation details.
- Add UTC timestamps and traceback locations to logs without exception text.
- Retry Celery tasks on transient Redis connection and timeout errors.
- Make health checks work under production settings; add opt-in TRUST_PROXY_TLS_HEADER.
- Stream storage writes and tolerate files removed during quota scans.
- Reduce the default media process timeout from 60 to 40 seconds, below Celery's limits.

## Phase 0.1 stabilization — unreleased

- Correct GitHub Actions Redis health-check argument quoting.
- Validate Trixie runtime images, apply supported OS updates and remove unused runtime package managers.
- Add form/CSRF/staff/logout/CORS and optional native-provider regression coverage.
- Correct operator login and database test setup instructions.
- Record passing local quality/runtime checks and unresolved container advisories in
  docs/phases/phase-0-verification.md; hosted CI, browser and real transcription remain pending.

## 0.1.0 — unreleased

Phase 0 Django/Celery foundation, local storage and synthetic media processing, optional
native transcription interface, Next.js dashboard, Docker development infrastructure,
quality checks, CI/security workflows and architecture documentation. No real platform
integration or publishing. See verification report for executed checks and limitations.
