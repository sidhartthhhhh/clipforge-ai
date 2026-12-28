# Phase 0 / 0.1 verification — 2026-12-02

## Outcome

Functional stabilization: **PASS** on local ARM64. Security gate: **FAIL**, unresolved
container advisories remain and require explicit risk review/acceptance or a separately
validated remediation before untrusted-media/public deployment. No risk acceptance is implied.
Hosted stabilization CI at `47754b2`: **10/14 PASS; four container scan checks FAIL**.
PR #2 is open. This follow-up performs no push or merge.
Phase 1 is functionally prepared, but is not security-cleared for real content ingestion.

## PR #2 hosted follow-up — 2026-12-02

Reviewed head `47754b24aba87fb9db8bda516e895028cd3c62ab` on
`fix/phase-0-stabilization`. Latest PR security run:
[46906429061](https://github.com/sidhartthhhhh/clipforge-ai/actions/runs/46906429061);
latest push security run:
[46906391038](https://github.com/sidhartthhhhh/clipforge-ai/actions/runs/46906391038).
Quality runs 46906429270 (PR) and 46906391544 (push) pass backend, frontend and Compose.
Dependency audits and Gitleaks also pass in both events. Only the two image scans fail
in each event. The original Redis service startup defect is now hosted-verified as fixed.
The existing local record contains 18 passing tests across unit/auth/media and integration,
with 86% unit-suite coverage. Successful tests/builds were not repeated in this follow-up.

Trivy JSON was downloaded with GitHub CLI and analyzed programmatically. Counts below
are package/advisory occurrences, not distinct CVEs. Complete reports remain in hosted
artifacts and ignored local `reports/hosted-*` directories. No secret values were printed.

| PR image | Total | Critical | High | Medium | Low | Unknown | Listed fixes | Secrets |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| backend | 2379 | 10 | 382 | 1242 | 571 | 174 | 0 | 0 |
| frontend | 212 | 0 | 50 | 75 | 78 | 9 | 0 | 0 |

Push artifacts match the PR artifacts exactly by CVE/package/version/severity/fix tuples.

Unique critical CVEs: **two backend, zero frontend**.

| CVE | Affected packages | Installed version | Fix availability / scanner status |
|---|---|---|---|
| CVE-2026-135736 | `ffmpeg`, `libavcodec61`, `libavdevice61`, `libavfilter10`, `libavformat61`, `libavutil59`, `libpostproc58`, `libswresample5`, `libswscale8` | 7:7.1.5-0+deb13u1 | None listed; fix_deferred |
| CVE-2026-6653 | `libxml2` | 2.12.7+dfsg+really2.9.14-2.1+deb13u3 | None listed; affected |

An empty FixedVersion means no fix is listed in this feed; it does not establish that no
upstream remedy exists anywhere. Further reachability or alternate-media-build analysis
would exceed this targeted follow-up and was not attempted.

Scoped review: security.yml already scans all severities with vulnerability/secret scanning,
exit code 1, and `if: always()` artifact upload. Both Dockerfiles already use Trixie updates
and remove unused package managers. No scanner configuration defect was confirmed. No
additional vulnerable dependency was established as safely removable: FFmpeg is required,
and removing its multimedia/XML libraries without dependency/behavior analysis is unsafe.
No workflow, Dockerfile, package version or security threshold changed; no rebuild occurred.

### Proposed security gate policy — approval required, NOT implemented

- Retain complete vulnerability and secret JSON, scanner/database metadata and image digest
  for every image/run, including failed gates; propose 90-day artifact retention.
- Fail closed on scanner errors, missing/malformed reports, any secret finding, and any
  HIGH/CRITICAL finding with a listed fix.
- Keep **every unresolved CRITICAL finding blocking by default**, even with no listed fix.
  An exception requires explicit maintainer approval per CVE/package/image scope, evidence
  of applicability, compensating controls, an owner and expiry no longer than 30 days.
  Expired, unapproved or scope-mismatched exceptions block automatically; findings stay visible.
- Proposed treatment of other findings: retain/report all; track unresolved HIGH with an owner
  and review date, and triage MEDIUM/LOW/UNKNOWN rather than failing solely on their presence.
  This changes current gate behavior and must not be adopted without approval.
- Re-evaluate on each build and the existing weekly schedule. A newly available fix invalidates
  a no-fix exception. Avoid blanket ignores and do not use `--ignore-unfixed` as the entire gate.

No exception or policy change is approved here. Under the unchanged current gate, PR #2 is
**not merge-ready**. The two critical CVEs remain explicit blockers even under the proposed
policy unless remediated or narrowly accepted. Browser checks are manual; real transcription
is deferred to Phase 2. No Phase 1 work was started.

## Baseline and confirmed root causes

The initial checkout was clean on `chore/phase-0-foundation`, not the branch named in the
request. Fetched `origin/main` at `8bddb9bd34698f5dde47dd2be4a99a7d9a41bb30` (merged PR #1),
then created `fix/phase-0-stabilization` from that merged baseline. Local main was not rewritten.
There was no existing phase verification report, so this file was created.

- [Latest main quality run 46718863822](https://github.com/sidhartthhhhh/clipforge-ai/actions/runs/46718863822):
  backend failed during Redis service container creation with `invalid reference format`,
  before checkout/dependency installation/tests. The runner's argument parsing did not handle
  the single-quoted multiword health command. Replaced it with double quotes. Docker accepted
  the corrected arguments in a disposable local probe, which was subsequently removed.
  Frontend and Compose jobs passed on main; no defects were inferred in those jobs.
- [Latest main security run 46718863471](https://github.com/sidhartthhhhh/clipforge-ai/actions/runs/46718863471):
  Trivy successfully scanned both images and returned exit 1 for findings. Reports existed
  and were downloaded. This was not a scanner execution/configuration failure. Dependency
  audits and Gitleaks artifacts were also inspected. Older PR runs 46718158292 / 46718158319
  were superseded by these relevant main runs; their failures were not assumed current.
- Container bases contained outdated OS packages and unused runtime pip/npm/Yarn tooling.
  Trixie candidates retained Python 3.12.13 and Node 22.23.1, installed supported OS updates,
  removed unused runtime package managers, and passed runtime/media checks. Lockfile installs,
  non-root users, health checks and all security thresholds/artifacts remain unchanged.
- Existing authentication worked, but tests bypassed the real login form and lacked CSRF,
  non-staff and logout-method coverage. Added regression tests; no auth framework replacement.
- README incorrectly said login was deferred and `make test` needed no database. Corrected
  login/operator setup and database prerequisites. No Phase 1 modules were introduced.

## Executed quality and runtime checks

| Check | Status | Evidence |
|---|---|---|
| `uv lock --check` | PASS | 127 packages resolved; no lockfile change |
| `uv run python manage.py check` | PASS | No issues |
| `uv run ruff check .` | PASS | All checks passed |
| `uv run ruff format --check .` | PASS | 65 files already formatted |
| `uv run mypy apps config packages` | PASS | 27 source files, no issues |
| `make test` | PASS | 17 passed, one integration test deselected; 86% coverage (269 statements, 38 missed) |
| `make integration` | PASS | One passed, 17 deselected; actual PostgreSQL and Redis |
| Frontend ESLint / Prettier / TypeScript | PASS | All three existing npm commands exit 0 |
| Frontend production build | PASS | Next.js 16.4.6 builds `/`, `/system`, not-found |
| Gitleaks committed-history scan | PASS | 72 commits scanned; no leaks; reports/gitleaks.json |
| Python dependency audit | PASS | No known vulnerabilities; reports/python-audit.json |
| npm dependency audit | PASS | Zero vulnerabilities; reports/npm-audit.json |
| Backend Docker build | PASS | Native ARM64 Trixie build; Python 3.12.13 / Django 5.2.19 |
| Frontend Docker build | PASS | Built after backend completed; Node 22.23.1 |
| AMD64 support | PASS (manifest only) | Both base-image manifests include linux/amd64 and linux/arm64; local AMD64 execution NOT RUN |
| PostgreSQL / Redis | PASS | Healthy; existing volumes preserved; native loopback ports 5433 / 6380 |
| Migrations | PASS | Migration service exit 0; no unapplied migrations |
| Backend / frontend / worker / Beat | PASS | All six long-running Compose services healthy |
| Existing smoke script | PASS | Live/ready, queued result, second-attempt retry, deliberate FAILURE, fresh Beat heartbeat |
| Liveness / readiness HTTP | PASS | Existing smoke script received HTTP 200 for both |
| Image login/template | PASS | `/app/templates/registration/login.html` exists; HTTP 200 and CSRF markup |
| Image FFmpeg / FFprobe | PASS | FFmpeg 7.1.5; synthetic source rendered to 360×640, metadata asserted |
| Non-root applications | PASS | Backend user app; frontend uid 1000 |
| `git diff --check` | PASS | No whitespace errors |
| Stabilization hosted CI | FAIL (security only) | At 47754b2, 10/14 pass; backend/frontend Trivy fail on push and PR |

Local runtime used `docker compose -f compose.yaml -f infrastructure/compose.native.yaml`
so native database mappings were preserved. No volumes or unrelated Docker projects were
removed. Runtime services remain running. Docker Desktop has about 4 GiB allocated on the
8 GiB host; the two image builds were sequential. No model downloads or paid calls occurred.

## Authentication and native AI

**PASS**: login HTTP 200, CSRF field, missing token rejected, untrusted origin rejected,
invalid credentials leave the session unauthenticated, staff form login establishes a
session, and non-staff receives 403 for status/schema/docs while staff receives 200.
GET logout returns 405; POST without CSRF returns 403; valid POST clears the session and
protected status again returns 403. Credentialed CORS allows localhost:3000 and rejects an
untrusted origin. Frontend fetch uses `credentials: "include"`; session cookies are HttpOnly
and SameSite=Lax. Production enforces secure cookies. Use matching localhost hostnames for
UI and backend; alternate deployments require explicit origin settings.

**NOT RUN — deferred to manual testing**: interactive browser verification. No browser automation capability was available
in this session; Django API tests and container HTTP checks are not claimed as browser tests.

**PASS**: provider interfaces import on native arm64, mock transcription works, absent input
raises FileNotFoundError, absent model directory raises ValueError, and missing mlx_whisper
raises ModuleNotFoundError only when the optional provider is invoked. Backend startup and
liveness succeed with it absent. The native dependency extra is restricted to Darwin ARM64;
Linux images omit extras. Existing native-worker documentation describes this separation.

**NOT RUN — deferred to Phase 2**: real native transcription. mlx_whisper is not installed in the project venv,
no model path is configured, and the standard Hugging Face model cache does not exist.
No claim is made about arbitrary model files elsewhere on the workstation. An approved
local model and optional dependencies must be provisioned explicitly before that smoke test.

## Container security evidence

Trivy 0.69.3, both vulnerability and secret scanners enabled, all severity levels retained.
Both after-scans completed and exited **1** because findings remain. No ignores or threshold
reductions were introduced. Counts are package/advisory occurrences, not unique CVEs and
not evidence that every advisory is reachable in the application.

Before: downloaded main-run AMD64 artifacts from 2026-12-01. After: local ARM64 images on
2026-12-02 with a refreshed vulnerability database. This is an operational before/after
comparison, not a same-architecture, frozen-database experiment. All current findings have
an empty FixedVersion in the scanner feed; that does not prove no fix exists anywhere.

| Image / scan | Total | Critical | High | Medium | Low | Unknown | Listed fix available | Secrets |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| backend before | 2735 | 20 | 467 | 1424 | 626 | 198 | 70 | 0 |
| backend after | 2379 | 10 | 382 | 1242 | 571 | 174 | 0 | 0 |
| frontend before | 311 | 6 | 60 | 137 | 92 | 16 | 68 | 0 |
| frontend after | 212 | 0 | 50 | 75 | 78 | 9 | 0 | 0 |

Decision: retain the tested Trixie migration. It reduced backend critical occurrences from
20 to 10, removed frontend critical findings, and left zero scanner-listed fixable findings
in either image. FFmpeg and application compatibility were exercised. Supported APT updates
are intentionally applied at image build time; OS package contents can change on rebuild,
while Python/npm dependencies remain lockfile-reproducible. No custom multimedia build or
unreviewed repository was introduced to bypass Debian advisories.

Residual critical advisories: `CVE-2026-135736` appears on FFmpeg 7:7.1.5-0+deb13u1 and eight
libav/libsw/postproc packages with scanner status `fix_deferred`; `CVE-2026-6653` appears on
libxml2 2.12.7+dfsg+really2.9.14-2.1+deb13u3 with status `affected`. Neither lists a fixed version.
Do not process untrusted real footage or expose this installation publicly on the basis of
this verification. Risk acceptance, if considered, must be explicit and scoped; none was granted.

Raw reports are retained locally in ignored `reports/`; originals remain downloadable as
`container-audit-backend` and `container-audit-frontend` from the linked main security run.
The following tables retain package/version/fix evidence in Git without committing large
scanner artifacts. Empty fixes are written as "none listed"; package-level counts may include
multiple advisories and severities.

<details>
<summary>backend before: affected packages and versions</summary>

| Package | Installed | Findings by severity | Fixed versions listed |
|---|---|---|---|
| apt | 2.6.1 | HIGH: 1, LOW: 1 | 2.6.2 |
| bash | 5.2.15-2+b13 | LOW: 1 | none listed |
| bsdutils | 1:2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| ca-certificates | 20230311+deb12u1 | UNKNOWN: 2 | 20250419~deb12u1; 20250419~deb12u2 |
| coreutils | 9.1-1 | LOW: 5 | none listed |
| dash | 0.5.12-2 | LOW: 2 | none listed |
| diffutils | 1:3.8-4 | LOW: 1 | none listed |
| dpkg | 1.21.23 | UNKNOWN: 1 | none listed |
| ffmpeg | 7:5.1.9-0+deb12u1 | CRITICAL: 1, HIGH: 35, MEDIUM: 126, LOW: 42, UNKNOWN: 18 | none listed |
| gcc-12-base | 12.2.0-14+deb12u1 | MEDIUM: 5, LOW: 2 | none listed |
| gpgv | 2.2.40-1.1+deb12u2 | MEDIUM: 2, LOW: 3 | none listed |
| gzip | 1.12-1 | HIGH: 1, MEDIUM: 1 | none listed |
| libacl1 | 2.3.1-3 | HIGH: 1, MEDIUM: 1 | none listed |
| libaom3 | 3.6.0-1+deb12u3 | CRITICAL: 1, HIGH: 1 | none listed |
| libapt-pkg6.0 | 2.6.1 | HIGH: 1, LOW: 1 | 2.6.2 |
| libasound2 | 1.2.8-1+b1 | MEDIUM: 4, LOW: 1 | none listed |
| libasound2-data | 1.2.8-1 | MEDIUM: 4, LOW: 1 | none listed |
| libass9 | 1:0.17.1-1+deb12u1 | LOW: 1 | none listed |
| libattr1 | 1:2.5.1-4 | MEDIUM: 1 | none listed |
| libavcodec59 | 7:5.1.9-0+deb12u1 | CRITICAL: 1, HIGH: 35, MEDIUM: 126, LOW: 42, UNKNOWN: 18 | none listed |
| libavdevice59 | 7:5.1.9-0+deb12u1 | CRITICAL: 1, HIGH: 35, MEDIUM: 126, LOW: 42, UNKNOWN: 18 | none listed |
| libavfilter8 | 7:5.1.9-0+deb12u1 | CRITICAL: 1, HIGH: 35, MEDIUM: 126, LOW: 42, UNKNOWN: 18 | none listed |
| libavformat59 | 7:5.1.9-0+deb12u1 | CRITICAL: 1, HIGH: 35, MEDIUM: 126, LOW: 42, UNKNOWN: 18 | none listed |
| libavutil57 | 7:5.1.9-0+deb12u1 | CRITICAL: 1, HIGH: 35, MEDIUM: 126, LOW: 42, UNKNOWN: 18 | none listed |
| libblkid1 | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| libbz2-1.0 | 1.0.8-5+b1 | MEDIUM: 1 | none listed |
| libc-bin | 2.36-9+deb12u14 | MEDIUM: 20, LOW: 10 | none listed |
| libc6 | 2.36-9+deb12u14 | MEDIUM: 20, LOW: 10 | none listed |
| libcaca0 | 0.99.beta20-3+deb12u1 | LOW: 1 | none listed |
| libcairo-gobject2 | 1.16.0-7 | LOW: 5 | none listed |
| libcairo2 | 1.16.0-7 | LOW: 5 | none listed |
| libcjson1 | 1.7.15-1+deb12u4 | HIGH: 5, MEDIUM: 1 | none listed |
| libdav1d6 | 1.0.0-2+deb12u1 | MEDIUM: 1 | none listed |
| libdbus-1-3 | 1.14.10-1~deb12u1 | MEDIUM: 3, LOW: 1, UNKNOWN: 1 | none listed |
| libelf1 | 0.188-2.1 | LOW: 7 | none listed |
| libexpat1 | 2.5.0-1+deb12u5 | HIGH: 4, MEDIUM: 5, LOW: 2, UNKNOWN: 2 | none listed |
| libflac12 | 1.4.2+ds-2 | MEDIUM: 2 | none listed |
| libfreetype6 | 2.12.1+dfsg-5+deb12u4 | MEDIUM: 1 | none listed |
| libgbm1 | 22.3.6-1+deb12u2 | LOW: 4 | none listed |
| libgcc-s1 | 12.2.0-14+deb12u1 | MEDIUM: 5, LOW: 2 | none listed |
| libgcrypt20 | 1.10.1-3+deb12u1 | LOW: 2 | none listed |
| libgdk-pixbuf-2.0-0 | 2.42.10+dfsg-1+deb12u4 | MEDIUM: 2, LOW: 1 | none listed |
| libgdk-pixbuf2.0-common | 2.42.10+dfsg-1+deb12u4 | MEDIUM: 2, LOW: 1 | none listed |
| libgfortran5 | 12.2.0-14+deb12u1 | MEDIUM: 5, LOW: 2 | none listed |
| libgl1 | 1.6.0-1 | LOW: 1 | none listed |
| libgl1-mesa-dri | 22.3.6-1+deb12u2 | LOW: 4 | none listed |
| libglapi-mesa | 22.3.6-1+deb12u2 | LOW: 4 | none listed |
| libglib2.0-0 | 2.74.6-2+deb12u9 | CRITICAL: 1, HIGH: 6, MEDIUM: 5, LOW: 1 | none listed |
| libglvnd0 | 1.6.0-1 | LOW: 1 | none listed |
| libglx-mesa0 | 22.3.6-1+deb12u2 | LOW: 4 | none listed |
| libglx0 | 1.6.0-1 | LOW: 1 | none listed |
| libgme0 | 0.6.3-6 | LOW: 2 | none listed |
| libgnutls30 | 3.7.9-2+deb12u7 | MEDIUM: 3, LOW: 6 | none listed |
| libgomp1 | 12.2.0-14+deb12u1 | MEDIUM: 5, LOW: 2 | none listed |
| libgssapi-krb5-2 | 1.20.1-2+deb12u5 | HIGH: 14, MEDIUM: 5, LOW: 4 | none listed |
| libharfbuzz0b | 6.0.0+dfsg-3 | HIGH: 1, MEDIUM: 1 | none listed |
| libjbig0 | 2.1-6.1 | LOW: 1 | none listed |
| libjxl0.7 | 0.7.0-10+deb12u1 | HIGH: 1, MEDIUM: 3, LOW: 1 | none listed |
| libk5crypto3 | 1.20.1-2+deb12u5 | HIGH: 14, MEDIUM: 5, LOW: 4 | none listed |
| libkrb5-3 | 1.20.1-2+deb12u5 | HIGH: 14, MEDIUM: 5, LOW: 4 | none listed |
| libkrb5support0 | 1.20.1-2+deb12u5 | HIGH: 14, MEDIUM: 5, LOW: 4 | none listed |
| liblcms2-2 | 2.14-2+deb12u1 | LOW: 1 | none listed |
| libllvm15 | 1:15.0.6-4+b1 | LOW: 10 | none listed |
| liblzma5 | 5.4.1-1+deb12u1 | UNKNOWN: 2 | 5.4.1-1+deb12u2 |
| libmbedcrypto7 | 2.28.3-1 | CRITICAL: 3, HIGH: 4, MEDIUM: 24, LOW: 7, UNKNOWN: 4 | none listed |
| libmfx1 | 22.5.4-1 | HIGH: 1, MEDIUM: 2, LOW: 3, UNKNOWN: 4 | none listed |
| libmount1 | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| libncursesw6 | 6.4-4 | HIGH: 1, MEDIUM: 1, LOW: 1 | none listed |
| libopenjp2-7 | 2.5.0-2+deb12u3 | MEDIUM: 3, LOW: 11, UNKNOWN: 1 | none listed |
| libp11-kit0 | 0.24.1-2 | MEDIUM: 2 | none listed |
| libpam-modules | 1.5.2-6+deb12u2 | HIGH: 1, MEDIUM: 3, LOW: 1 | 1.5.2-6+deb12u3 |
| libpam-modules-bin | 1.5.2-6+deb12u2 | HIGH: 1, MEDIUM: 3, LOW: 1 | 1.5.2-6+deb12u3 |
| libpam-runtime | 1.5.2-6+deb12u2 | HIGH: 1, MEDIUM: 3, LOW: 1 | 1.5.2-6+deb12u3 |
| libpam0g | 1.5.2-6+deb12u2 | HIGH: 1, MEDIUM: 3, LOW: 1 | 1.5.2-6+deb12u3 |
| libpcre2-8-0 | 10.42-1 | HIGH: 4, MEDIUM: 3 | 10.42-1+deb12u1; 10.42-1+deb12u2 |
| libpixman-1-0 | 0.42.2-1 | LOW: 1 | none listed |
| libpng16-16 | 1.6.39-2+deb12u6 | LOW: 4 | none listed |
| libpostproc56 | 7:5.1.9-0+deb12u1 | CRITICAL: 1, HIGH: 35, MEDIUM: 126, LOW: 42, UNKNOWN: 18 | none listed |
| libquadmath0 | 12.2.0-14+deb12u1 | MEDIUM: 5, LOW: 2 | none listed |
| libseccomp2 | 2.5.4-1+deb12u1 | UNKNOWN: 7 | none listed |
| libslang2 | 2.3.3-3 | LOW: 2 | none listed |
| libsmartcols1 | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| libsndfile1 | 1.2.0-1+deb12u1 | HIGH: 1, MEDIUM: 4, LOW: 1 | none listed |
| libspeex1 | 1.2.1-2 | MEDIUM: 1 | none listed |
| libsqlite3-0 | 3.40.1-2+deb12u2 | CRITICAL: 1, HIGH: 5, MEDIUM: 9, LOW: 4 | none listed |
| libssl3 | 3.0.20-1~deb12u2 | HIGH: 1, MEDIUM: 9, LOW: 8 | 3.0.22-1~deb12u1; 3.0.22-1~deb12u2 |
| libstdc++6 | 12.2.0-14+deb12u1 | MEDIUM: 5, LOW: 2 | none listed |
| libswresample4 | 7:5.1.9-0+deb12u1 | CRITICAL: 1, HIGH: 35, MEDIUM: 126, LOW: 42, UNKNOWN: 18 | none listed |
| libswscale6 | 7:5.1.9-0+deb12u1 | CRITICAL: 1, HIGH: 35, MEDIUM: 126, LOW: 42, UNKNOWN: 18 | none listed |
| libsystemd0 | 252.39-1~deb12u2 | HIGH: 1, MEDIUM: 1, LOW: 4 | none listed |
| libtasn1-6 | 4.19.0-2+deb12u1 | LOW: 1 | none listed |
| libtheora0 | 1.1.1+dfsg.1-16.1+deb12u1 | LOW: 1 | none listed |
| libtiff6 | 4.5.0-6+deb12u4 | HIGH: 4, MEDIUM: 2, LOW: 18 | none listed |
| libtinfo6 | 6.4-4 | HIGH: 1, MEDIUM: 1, LOW: 1 | none listed |
| libtirpc-common | 1.3.3+ds-1 | MEDIUM: 3 | none listed |
| libtirpc3 | 1.3.3+ds-1 | MEDIUM: 3 | none listed |
| libudev1 | 252.39-1~deb12u2 | HIGH: 1, MEDIUM: 1, LOW: 4 | none listed |
| libusb-1.0-0 | 2:1.0.26-1 | MEDIUM: 2 | none listed |
| libuuid1 | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| libva-drm2 | 2.17.0-1 | MEDIUM: 1 | none listed |
| libva-x11-2 | 2.17.0-1 | MEDIUM: 1 | none listed |
| libva2 | 2.17.0-1 | MEDIUM: 1 | none listed |
| libx11-6 | 2:1.8.4-2+deb12u2 | HIGH: 1, MEDIUM: 3 | none listed |
| libx11-data | 2:1.8.4-2+deb12u2 | HIGH: 1, MEDIUM: 3 | none listed |
| libx11-xcb1 | 2:1.8.4-2+deb12u2 | HIGH: 1, MEDIUM: 3 | none listed |
| libx264-164 | 2:0.164.3095+gitbaee400-3 | LOW: 1 | none listed |
| libxi6 | 2:1.8-1+b1 | HIGH: 2, MEDIUM: 7 | none listed |
| libxml2 | 2.9.14+dfsg-1.3~deb12u6 | CRITICAL: 1, HIGH: 6, MEDIUM: 3, LOW: 1, UNKNOWN: 6 | none listed |
| libxrender1 | 1:0.9.10-1.1 | HIGH: 1 | none listed |
| libzstd1 | 1.5.4+dfsg2-5 | HIGH: 1 | 1.5.4+dfsg2-5+deb12u1 |
| libzvbi-common | 0.2.41-1+deb12u1 | LOW: 1 | none listed |
| libzvbi0 | 0.2.41-1+deb12u1 | LOW: 1 | none listed |
| login | 1:4.13+dfsg1-1+deb12u2 | LOW: 3, UNKNOWN: 1 | none listed |
| mount | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| ncurses-base | 6.4-4 | HIGH: 1, MEDIUM: 1, LOW: 1 | none listed |
| ncurses-bin | 6.4-4 | HIGH: 1, MEDIUM: 1, LOW: 1 | none listed |
| openssl | 3.0.20-1~deb12u2 | HIGH: 1, MEDIUM: 9, LOW: 8 | 3.0.22-1~deb12u1; 3.0.22-1~deb12u2 |
| passwd | 1:4.13+dfsg1-1+deb12u2 | LOW: 3, UNKNOWN: 1 | none listed |
| perl-base | 5.36.0-7+deb12u3 | CRITICAL: 3, HIGH: 5, MEDIUM: 8, LOW: 2, UNKNOWN: 1 | 5.36.0-7+deb12u4 |
| pip | 25.0.1 | MEDIUM: 5, LOW: 1 | 25.3; 26.0; 26.1; 26.1.2; 26.2.0 |
| sysvinit-utils | 3.06-4 | LOW: 1 | none listed |
| tar | 1.34+dfsg-1.2+deb12u1 | MEDIUM: 3, LOW: 2 | none listed |
| tzdata | 2026b-0+deb12u1 | UNKNOWN: 3 | 2026c-0+deb12u1; 2026e-0+deb12u1; 2026f-0+deb12u1 |
| util-linux | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| util-linux-extra | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| zlib1g | 1:1.2.13.dfsg-1 | CRITICAL: 1, HIGH: 1, MEDIUM: 1 | 1:1.2.13.dfsg-1+deb12u1 |

</details>

<details>
<summary>backend after: affected packages and versions</summary>

| Package | Installed | Findings by severity | Fixed versions listed |
|---|---|---|---|
| apt | 3.0.4 | LOW: 1 | none listed |
| bash | 5.2.37-2+b10 | LOW: 1 | none listed |
| bsdutils | 1:2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| coreutils | 9.7-3 | LOW: 4 | none listed |
| dash | 0.5.12-12 | LOW: 2 | none listed |
| diffutils | 1:3.10-4 | LOW: 1 | none listed |
| dpkg | 1.22.22 | UNKNOWN: 1 | none listed |
| ffmpeg | 7:7.1.5-0+deb13u1 | CRITICAL: 1, HIGH: 34, MEDIUM: 117, LOW: 42, UNKNOWN: 17 | none listed |
| gcc-14-base | 14.2.0-19 | MEDIUM: 6, LOW: 1 | none listed |
| libacl1 | 2.3.2-2+b1 | HIGH: 1, MEDIUM: 1 | none listed |
| libapt-pkg7.0 | 3.0.4 | LOW: 1 | none listed |
| libasound2-data | 1.2.14-1+deb13u1 | MEDIUM: 3, LOW: 1 | none listed |
| libasound2t64 | 1.2.14-1+deb13u1 | MEDIUM: 3, LOW: 1 | none listed |
| libass9 | 1:0.17.3-1+deb13u1 | LOW: 1 | none listed |
| libatomic1 | 14.2.0-19 | MEDIUM: 6, LOW: 1 | none listed |
| libattr1 | 1:2.5.2-3 | MEDIUM: 1 | none listed |
| libavcodec61 | 7:7.1.5-0+deb13u1 | CRITICAL: 1, HIGH: 34, MEDIUM: 117, LOW: 42, UNKNOWN: 17 | none listed |
| libavdevice61 | 7:7.1.5-0+deb13u1 | CRITICAL: 1, HIGH: 34, MEDIUM: 117, LOW: 42, UNKNOWN: 17 | none listed |
| libavfilter10 | 7:7.1.5-0+deb13u1 | CRITICAL: 1, HIGH: 34, MEDIUM: 117, LOW: 42, UNKNOWN: 17 | none listed |
| libavformat61 | 7:7.1.5-0+deb13u1 | CRITICAL: 1, HIGH: 34, MEDIUM: 117, LOW: 42, UNKNOWN: 17 | none listed |
| libavutil59 | 7:7.1.5-0+deb13u1 | CRITICAL: 1, HIGH: 34, MEDIUM: 117, LOW: 42, UNKNOWN: 17 | none listed |
| libblkid1 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| libbz2-1.0 | 1.0.8-6 | MEDIUM: 1 | none listed |
| libc-bin | 2.41-12+deb13u5 | MEDIUM: 5, LOW: 9 | none listed |
| libc6 | 2.41-12+deb13u5 | MEDIUM: 5, LOW: 9 | none listed |
| libcaca0 | 0.99.beta20-5+deb13u1 | LOW: 1 | none listed |
| libcairo-gobject2 | 1.18.4-1+b1 | LOW: 3 | none listed |
| libcairo2 | 1.18.4-1+b1 | LOW: 3 | none listed |
| libcjson1 | 1.7.18-3.1+deb13u1 | HIGH: 5, MEDIUM: 1 | none listed |
| libdbus-1-3 | 1.16.2-2 | MEDIUM: 3, LOW: 1, UNKNOWN: 1 | none listed |
| libelf1t64 | 0.192-4 | LOW: 7 | none listed |
| libexpat1 | 2.9.0-1~deb13u1 | HIGH: 4, MEDIUM: 5, UNKNOWN: 4 | none listed |
| libflac14 | 1.5.0+ds-2 | MEDIUM: 2 | none listed |
| libgbm1 | 25.0.7-2+deb13u1 | LOW: 4 | none listed |
| libgcc-s1 | 14.2.0-19 | MEDIUM: 6, LOW: 1 | none listed |
| libgdk-pixbuf-2.0-0 | 2.42.12+dfsg-4+deb13u1 | MEDIUM: 2, LOW: 1 | none listed |
| libgdk-pixbuf2.0-common | 2.42.12+dfsg-4+deb13u1 | MEDIUM: 2, LOW: 1 | none listed |
| libgfortran5 | 14.2.0-19 | MEDIUM: 6, LOW: 1 | none listed |
| libgl1 | 1.7.0-1+b2 | LOW: 1 | none listed |
| libgl1-mesa-dri | 25.0.7-2+deb13u1 | LOW: 4 | none listed |
| libglib2.0-0t64 | 2.84.4-3~deb13u5 | MEDIUM: 3, LOW: 1 | none listed |
| libglvnd0 | 1.7.0-1+b2 | LOW: 1 | none listed |
| libglx-mesa0 | 25.0.7-2+deb13u1 | LOW: 4 | none listed |
| libglx0 | 1.7.0-1+b2 | LOW: 1 | none listed |
| libgme0 | 0.6.3-7+b2 | LOW: 2 | none listed |
| libgnutls30t64 | 3.8.9-3+deb13u4 | MEDIUM: 3, LOW: 6 | none listed |
| libgomp1 | 14.2.0-19 | MEDIUM: 6, LOW: 1 | none listed |
| libgssapi-krb5-2 | 1.21.3-5+deb13u2 | MEDIUM: 2, LOW: 3 | none listed |
| libjbig0 | 2.1-6.1+b2 | LOW: 1 | none listed |
| libjxl0.11 | 0.11.2-0.1~deb13u3 | MEDIUM: 1, LOW: 1 | none listed |
| libk5crypto3 | 1.21.3-5+deb13u2 | MEDIUM: 2, LOW: 3 | none listed |
| libkrb5-3 | 1.21.3-5+deb13u2 | MEDIUM: 2, LOW: 3 | none listed |
| libkrb5support0 | 1.21.3-5+deb13u2 | MEDIUM: 2, LOW: 3 | none listed |
| liblastlog2-2 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| liblcms2-2 | 2.16-2+deb13u2 | LOW: 1 | none listed |
| libllvm19 | 1:19.1.7-3+b1 | LOW: 3 | none listed |
| libmbedcrypto16 | 3.6.6-0.1~deb13u1 | MEDIUM: 14, LOW: 5, UNKNOWN: 3 | none listed |
| libmount1 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| libncursesw6 | 6.5+20250216-2 | HIGH: 1, LOW: 1 | none listed |
| libopenjp2-7 | 2.5.3-2.1~deb13u2 | MEDIUM: 3, LOW: 11, UNKNOWN: 1 | none listed |
| libp11-kit0 | 0.25.5-3 | MEDIUM: 2 | none listed |
| libpam-modules | 1.7.0-5 | MEDIUM: 1, LOW: 1 | none listed |
| libpam-modules-bin | 1.7.0-5 | MEDIUM: 1, LOW: 1 | none listed |
| libpam-runtime | 1.7.0-5 | MEDIUM: 1, LOW: 1 | none listed |
| libpam0g | 1.7.0-5 | MEDIUM: 1, LOW: 1 | none listed |
| libpixman-1-0 | 0.44.0-3 | LOW: 1 | none listed |
| libpng16-16t64 | 1.6.48-1+deb13u6 | LOW: 2 | none listed |
| libpostproc58 | 7:7.1.5-0+deb13u1 | CRITICAL: 1, HIGH: 34, MEDIUM: 117, LOW: 42, UNKNOWN: 17 | none listed |
| libseccomp2 | 2.6.0-2 | UNKNOWN: 7 | none listed |
| libslang2 | 2.3.3-5+b2 | LOW: 2 | none listed |
| libsmartcols1 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| libsndfile1 | 1.2.2-2+deb13u1 | HIGH: 1, MEDIUM: 3, LOW: 1 | none listed |
| libspeex1 | 1.2.1-3 | MEDIUM: 1 | none listed |
| libsqlite3-0 | 3.46.1-7+deb13u2 | HIGH: 3, MEDIUM: 8, LOW: 3 | none listed |
| libssl3t64 | 3.5.9-1~deb13u1 | HIGH: 2, MEDIUM: 8, LOW: 5 | none listed |
| libstdc++6 | 14.2.0-19 | MEDIUM: 6, LOW: 1 | none listed |
| libswresample5 | 7:7.1.5-0+deb13u1 | CRITICAL: 1, HIGH: 34, MEDIUM: 117, LOW: 42, UNKNOWN: 17 | none listed |
| libswscale8 | 7:7.1.5-0+deb13u1 | CRITICAL: 1, HIGH: 34, MEDIUM: 117, LOW: 42, UNKNOWN: 17 | none listed |
| libsystemd0 | 257.13-1~deb13u1 | HIGH: 1, MEDIUM: 1, LOW: 4 | none listed |
| libtheoradec1 | 1.2.0~alpha1+dfsg-6 | LOW: 1 | none listed |
| libtheoraenc1 | 1.2.0~alpha1+dfsg-6 | LOW: 1 | none listed |
| libtiff6 | 4.7.0-3+deb13u3 | HIGH: 1, MEDIUM: 2, LOW: 11 | none listed |
| libtinfo6 | 6.5+20250216-2 | HIGH: 1, LOW: 1 | none listed |
| libudev1 | 257.13-1~deb13u1 | HIGH: 1, MEDIUM: 1, LOW: 4 | none listed |
| libusb-1.0-0 | 2:1.0.28-1 | MEDIUM: 2 | none listed |
| libuuid1 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| libva-drm2 | 2.22.0-3 | MEDIUM: 1 | none listed |
| libva-x11-2 | 2.22.0-3 | MEDIUM: 1 | none listed |
| libva2 | 2.22.0-3 | MEDIUM: 1 | none listed |
| libx11-6 | 2:1.8.12-1 | HIGH: 1, MEDIUM: 3 | none listed |
| libx11-data | 2:1.8.12-1 | HIGH: 1, MEDIUM: 3 | none listed |
| libx11-xcb1 | 2:1.8.12-1 | HIGH: 1, MEDIUM: 3 | none listed |
| libx264-164 | 2:0.164.3108+git31e19f9-2+b1 | LOW: 1 | none listed |
| libxi6 | 2:1.8.2-1 | HIGH: 2, MEDIUM: 7 | none listed |
| libxml2 | 2.12.7+dfsg+really2.9.14-2.1+deb13u3 | CRITICAL: 1, HIGH: 6, MEDIUM: 6, LOW: 2, UNKNOWN: 3 | none listed |
| libxrender1 | 1:0.9.12-1 | HIGH: 1 | none listed |
| libzvbi-common | 0.2.44-1 | LOW: 1 | none listed |
| libzvbi0t64 | 0.2.44-1 | LOW: 1 | none listed |
| login | 1:4.16.0-2+really2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| login.defs | 1:4.17.4-2+deb13u1 | LOW: 3 | none listed |
| mesa-libgallium | 25.0.7-2+deb13u1 | LOW: 4 | none listed |
| mount | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| ncurses-base | 6.5+20250216-2 | HIGH: 1, LOW: 1 | none listed |
| ncurses-bin | 6.5+20250216-2 | HIGH: 1, LOW: 1 | none listed |
| openssl | 3.5.9-1~deb13u1 | HIGH: 2, MEDIUM: 8, LOW: 5 | none listed |
| openssl-provider-legacy | 3.5.9-1~deb13u1 | HIGH: 2, MEDIUM: 8, LOW: 5 | none listed |
| passwd | 1:4.17.4-2+deb13u1 | LOW: 3 | none listed |
| perl-base | 5.40.1-6+deb13u1 | HIGH: 1, MEDIUM: 2, LOW: 1, UNKNOWN: 1 | none listed |
| sysvinit-utils | 3.14-4 | LOW: 1 | none listed |
| tar | 1.35+dfsg-3.1 | MEDIUM: 3, LOW: 2 | none listed |
| util-linux | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |

</details>

<details>
<summary>frontend before: affected packages and versions</summary>

| Package | Installed | Findings by severity | Fixed versions listed |
|---|---|---|---|
| @sigstore/core | 2.0.0 | MEDIUM: 1 | 3.2.1 |
| apt | 2.6.1 | HIGH: 1, LOW: 1 | 2.6.2 |
| bash | 5.2.15-2+b13 | LOW: 1 | none listed |
| brace-expansion | 2.0.2 | HIGH: 5, MEDIUM: 2 | 1.1.18, 2.1.4, 3.0.6, 5.0.9; 5.0.10, 3.0.7, 2.1.5, 1.1.19; 5.0.11, 3.0.8, 2.1.6, 1.1.20; 5.0.12, 3.0.9, 2.1.7, 1.1.21; 5.0.5, 3.0.2, 2.0.3, 1.1.13; 5.0.7, 1.1.16, 2.1.2; 5.0.8, 3.0.3, 2.1.3, 1.1.17 |
| bsdutils | 1:2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| coreutils | 9.1-1 | LOW: 5 | none listed |
| cross-spawn | 7.0.6 | CRITICAL: 1 | 7.1.0, 6.0.7 |
| dash | 0.5.12-2 | LOW: 2 | none listed |
| diffutils | 1:3.8-4 | LOW: 1 | none listed |
| dpkg | 1.21.23 | UNKNOWN: 1 | none listed |
| gcc-12-base | 12.2.0-14+deb12u1 | MEDIUM: 5, LOW: 2 | none listed |
| glob | 10.5.0 | MEDIUM: 1 | 14.0.2, 13.0.7 |
| gpgv | 2.2.40-1.1+deb12u2 | MEDIUM: 2, LOW: 3 | none listed |
| gzip | 1.12-1 | HIGH: 1, MEDIUM: 1 | none listed |
| ip-address | 10.1.0 | HIGH: 1, MEDIUM: 5 | 10.1.1; 10.3.1; 10.5.1; 10.7.1; 10.7.4 |
| libacl1 | 2.3.1-3 | HIGH: 1, MEDIUM: 1 | none listed |
| libapt-pkg6.0 | 2.6.1 | HIGH: 1, LOW: 1 | 2.6.2 |
| libattr1 | 1:2.5.1-4 | MEDIUM: 1 | none listed |
| libblkid1 | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| libbz2-1.0 | 1.0.8-5+b1 | MEDIUM: 1 | none listed |
| libc-bin | 2.36-9+deb12u14 | MEDIUM: 20, LOW: 10 | none listed |
| libc6 | 2.36-9+deb12u14 | MEDIUM: 20, LOW: 10 | none listed |
| libgcc-s1 | 12.2.0-14+deb12u1 | MEDIUM: 5, LOW: 2 | none listed |
| libgcrypt20 | 1.10.1-3+deb12u1 | LOW: 2 | none listed |
| libgnutls30 | 3.7.9-2+deb12u7 | MEDIUM: 3, LOW: 6 | none listed |
| liblzma5 | 5.4.1-1+deb12u1 | UNKNOWN: 2 | 5.4.1-1+deb12u2 |
| libmount1 | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| libp11-kit0 | 0.24.1-2 | MEDIUM: 2 | none listed |
| libpam-modules | 1.5.2-6+deb12u2 | HIGH: 1, MEDIUM: 3, LOW: 1 | 1.5.2-6+deb12u3 |
| libpam-modules-bin | 1.5.2-6+deb12u2 | HIGH: 1, MEDIUM: 3, LOW: 1 | 1.5.2-6+deb12u3 |
| libpam-runtime | 1.5.2-6+deb12u2 | HIGH: 1, MEDIUM: 3, LOW: 1 | 1.5.2-6+deb12u3 |
| libpam0g | 1.5.2-6+deb12u2 | HIGH: 1, MEDIUM: 3, LOW: 1 | 1.5.2-6+deb12u3 |
| libpcre2-8-0 | 10.42-1 | HIGH: 4, MEDIUM: 3 | 10.42-1+deb12u1; 10.42-1+deb12u2 |
| libseccomp2 | 2.5.4-1+deb12u1 | UNKNOWN: 7 | none listed |
| libsmartcols1 | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| libstdc++6 | 12.2.0-14+deb12u1 | MEDIUM: 5, LOW: 2 | none listed |
| libsystemd0 | 252.39-1~deb12u2 | HIGH: 1, MEDIUM: 1, LOW: 4 | none listed |
| libtasn1-6 | 4.19.0-2+deb12u1 | LOW: 1 | none listed |
| libtinfo6 | 6.4-4 | HIGH: 1, MEDIUM: 1, LOW: 1 | none listed |
| libudev1 | 252.39-1~deb12u2 | HIGH: 1, MEDIUM: 1, LOW: 4 | none listed |
| libuuid1 | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| libzstd1 | 1.5.4+dfsg2-5 | HIGH: 1 | 1.5.4+dfsg2-5+deb12u1 |
| login | 1:4.13+dfsg1-1+deb12u2 | LOW: 3, UNKNOWN: 1 | none listed |
| minimatch | 9.0.9 | MEDIUM: 1 | 11.0.1 |
| mount | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| ncurses-base | 6.4-4 | HIGH: 1, MEDIUM: 1, LOW: 1 | none listed |
| ncurses-bin | 6.4-4 | HIGH: 1, MEDIUM: 1, LOW: 1 | none listed |
| pacote | 19.0.2 | HIGH: 1 | 21.5.1 |
| pacote | 20.0.1 | HIGH: 1 | 21.5.1 |
| passwd | 1:4.13+dfsg1-1+deb12u2 | LOW: 3, UNKNOWN: 1 | none listed |
| perl-base | 5.36.0-7+deb12u3 | CRITICAL: 3, HIGH: 5, MEDIUM: 8, LOW: 2, UNKNOWN: 1 | 5.36.0-7+deb12u4 |
| picomatch | 4.0.3 | HIGH: 1, MEDIUM: 1 | 4.0.4, 3.0.2, 2.3.2 |
| postcss-selector-parser | 7.1.1 | MEDIUM: 1, LOW: 1 | 6.1.3, 7.1.3; 7.1.6, 6.1.5 |
| sigstore | 3.1.0 | HIGH: 1 | 4.1.1 |
| sysvinit-utils | 3.06-4 | LOW: 1 | none listed |
| tar | 1.34+dfsg-1.2+deb12u1 | MEDIUM: 3, LOW: 2 | none listed |
| tar | 7.5.11 | CRITICAL: 1, HIGH: 2, MEDIUM: 3 | 7.5.16; 7.5.17; 7.5.18; 7.5.19; 7.5.21 |
| tzdata | 2026b-0+deb12u1 | UNKNOWN: 3 | 2026c-0+deb12u1; 2026e-0+deb12u1; 2026f-0+deb12u1 |
| util-linux | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| util-linux-extra | 2.38.1-5+deb12u3 | HIGH: 3, MEDIUM: 3, LOW: 2 | none listed |
| zlib1g | 1:1.2.13.dfsg-1 | CRITICAL: 1, HIGH: 1, MEDIUM: 1 | 1:1.2.13.dfsg-1+deb12u1 |

</details>

<details>
<summary>frontend after: affected packages and versions</summary>

| Package | Installed | Findings by severity | Fixed versions listed |
|---|---|---|---|
| apt | 3.0.4 | LOW: 1 | none listed |
| bash | 5.2.37-2+b10 | LOW: 1 | none listed |
| bsdutils | 1:2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| coreutils | 9.7-3 | LOW: 4 | none listed |
| dash | 0.5.12-12 | LOW: 2 | none listed |
| diffutils | 1:3.10-4 | LOW: 1 | none listed |
| dpkg | 1.22.22 | UNKNOWN: 1 | none listed |
| gcc-14-base | 14.2.0-19 | MEDIUM: 6, LOW: 1 | none listed |
| libacl1 | 2.3.2-2+b1 | HIGH: 1, MEDIUM: 1 | none listed |
| libapt-pkg7.0 | 3.0.4 | LOW: 1 | none listed |
| libattr1 | 1:2.5.2-3 | MEDIUM: 1 | none listed |
| libblkid1 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| libbz2-1.0 | 1.0.8-6 | MEDIUM: 1 | none listed |
| libc-bin | 2.41-12+deb13u5 | MEDIUM: 5, LOW: 9 | none listed |
| libc6 | 2.41-12+deb13u5 | MEDIUM: 5, LOW: 9 | none listed |
| libgcc-s1 | 14.2.0-19 | MEDIUM: 6, LOW: 1 | none listed |
| liblastlog2-2 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| libmount1 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| libpam-modules | 1.7.0-5 | MEDIUM: 1, LOW: 1 | none listed |
| libpam-modules-bin | 1.7.0-5 | MEDIUM: 1, LOW: 1 | none listed |
| libpam-runtime | 1.7.0-5 | MEDIUM: 1, LOW: 1 | none listed |
| libpam0g | 1.7.0-5 | MEDIUM: 1, LOW: 1 | none listed |
| libseccomp2 | 2.6.0-2 | UNKNOWN: 7 | none listed |
| libsmartcols1 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| libsqlite3-0 | 3.46.1-7+deb13u2 | HIGH: 3, MEDIUM: 8, LOW: 3 | none listed |
| libssl3t64 | 3.5.9-1~deb13u1 | HIGH: 2, MEDIUM: 8, LOW: 5 | none listed |
| libstdc++6 | 14.2.0-19 | MEDIUM: 6, LOW: 1 | none listed |
| libsystemd0 | 257.13-1~deb13u1 | HIGH: 1, MEDIUM: 1, LOW: 4 | none listed |
| libtinfo6 | 6.5+20250216-2 | HIGH: 1, LOW: 1 | none listed |
| libudev1 | 257.13-1~deb13u1 | HIGH: 1, MEDIUM: 1, LOW: 4 | none listed |
| libuuid1 | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| login | 1:4.16.0-2+really2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| login.defs | 1:4.17.4-2+deb13u1 | LOW: 3 | none listed |
| mount | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |
| ncurses-base | 6.5+20250216-2 | HIGH: 1, LOW: 1 | none listed |
| ncurses-bin | 6.5+20250216-2 | HIGH: 1, LOW: 1 | none listed |
| openssl-provider-legacy | 3.5.9-1~deb13u1 | HIGH: 2, MEDIUM: 8, LOW: 5 | none listed |
| passwd | 1:4.17.4-2+deb13u1 | LOW: 3 | none listed |
| perl-base | 5.40.1-6+deb13u1 | HIGH: 1, MEDIUM: 2, LOW: 1, UNKNOWN: 1 | none listed |
| sysvinit-utils | 3.14-4 | LOW: 1 | none listed |
| tar | 1.35+dfsg-3.1 | MEDIUM: 3, LOW: 2 | none listed |
| util-linux | 2.41.5-0+deb13u1 | HIGH: 4, MEDIUM: 1, LOW: 1 | none listed |

</details>

### Artifact hashes and image identity

- `trivy-backend.json` SHA-256 `65a117f2812c5b708611ee0c4723028c6983a3dc4974ddab4b936ecb3d754aa8`
- `trivy-before-backend.json` SHA-256 `f1f47a0da692686a8dff365eec23bd37677506dc87cb64676d210d36091a0877`
- `trivy-before-frontend.json` SHA-256 `1fc1923995e132653d9f4d57a2420e38f05cee545e8f66007c18858e4cb78c01`
- `trivy-frontend.json` SHA-256 `06ad44d9272c580fddf2bdfa885fa79f45055f6525f6c18f722113b79e2d15de`

```text
[clipforge-backend:latest] sha256:e59a56e19f08765a5a23dc5b4215fa420dd18aef71c3cbee5f58e24e88c213af arm64 app
[clipforge-frontend:latest] sha256:cc00c4bc1d8dabccf164728619ce51407fa33abfa7ed2f44ceb37991849d4db5 arm64 node
```

## Handover and remaining decisions

Changes are limited to the CI health-check quoting, two Dockerfiles, regression tests,
README corrections, CHANGELOG and this report. Existing application behavior was preserved.
The stabilization branch contains focused Conventional Commits; no main history rewrite,
push, merge, paid resource or Phase 1 work was performed.

Remaining decisions: resolve or explicitly review the unresolved container risk and approve
any proposed gate-policy change. Hosted application quality and Compose runtime passed at
47754b2; container security remains FAIL. Browser verification is deferred to manual testing,
and real transcription to Phase 2. This documentation-only follow-up is not pushed.
