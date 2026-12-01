# Engineering standards

Work in the requested branch; preserve unrelated changes. Never push, open a PR or merge
without explicit authorization. Read the architecture decisions before changing boundaries.
Keep the modular monolith; create business apps only with implemented use cases.
Use Python 3.12, uv.lock and npm ci. Run make check and relevant integration/smoke tests.
Report actual PASS/FAIL/BLOCKED/NOT RUN evidence; never claim hosted CI from local results.
Use synthetic or licensed fixtures only. No real uploads, paid APIs, model downloads or
cloud provisioning without explicit authorization. Permissions fail closed. Never bypass
platform restrictions. Treat media and AI output as untrusted. Do not log secrets/payloads.
Bound subprocesses and network calls; use argument arrays, not shell=True. Preserve
idempotency and at-least-once semantics. Tests must cover trust boundaries and failures.
Update docs and lockfiles with changes. Security findings must remain visible until fixed.
