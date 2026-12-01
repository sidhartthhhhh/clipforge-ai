# Security

This is a local development foundation, not a public production deployment.
Report vulnerabilities privately to the repository owner using GitHub private vulnerability
reporting if enabled; otherwise request a private contact without posting exploit secrets.
Do not attach OAuth tokens, .env files or copyrighted footage to issues.

Keep dependencies and container OS packages patched. Use make security plus the security
workflow; review reports even when scanners fail. No vulnerability exceptions are approved.
Future OAuth tokens require envelope encryption, rotation, revocation and least-privilege
scopes. Publishing credentials must never be made available to model prompts or browsers.
