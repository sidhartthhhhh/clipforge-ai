# Phase 0 implementation plan

Inspected 2026-12-01: clean branch `chore/phase-0-foundation`, initial commit `29cebf0`.
macOS 27.0.1, ARM64, 8 GiB RAM, 261 GiB disk available. Git 2.54.0,
gh 2.95.0, uv 0.13.10, Python 3.12.13 available alongside default 3.14.6,
Node 22.23.1, npm 10.9.8, Docker 29.4.0 / Compose 5.1.1, FFmpeg/FFprobe 9.1.
Docker server confirmed aarch64 after sandbox permission. No global installs planned.

1. Record decisions and resolve locked compatible dependencies.
2. Build Django core, health and automation with protected operations.
3. Add Compose services and native worker connection override.
4. Implement bounded local storage, media tools and mock transcription.
5. Build a responsive Next dashboard with actual health responses.
6. Add quality tools, meaningful unit/integration/media tests and CI scanners.
7. Execute checks, address failures, record evidence and pending checks.

Use Python 3.12 and Django 5.2 LTS; confirm through dependency resolution and tests.
Keep only three Django apps. No discovery, downloads, OAuth, uploads or paid APIs.
No models downloaded. No push, PR or merge. Local test services may be started.
