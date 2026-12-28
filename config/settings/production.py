from .base import *  # noqa: F403
from .base import ALLOWED_HOSTS, env

if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS or "localhost" in ALLOWED_HOSTS:
    raise ValueError("Production requires explicit external allowed hosts")
SECURE_SSL_REDIRECT = True
# Opt in only behind a proxy that strips client-supplied X-Forwarded-Proto; otherwise spoofable.
if env.bool("TRUST_PROXY_TLS_HEADER", default=False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# Container probes use plain HTTP inside the private network; responses are aggregate only.
SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/(live|ready)/$"]
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
