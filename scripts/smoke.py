"""Execute inside the backend container after worker and Beat startup."""

import os
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
import django

django.setup()
from django.conf import settings  # noqa: E402
from redis import Redis  # noqa: E402

from apps.automation.tasks import demonstrate  # noqa: E402

for endpoint in ("live", "ready"):
    with urllib.request.urlopen(
        f"http://localhost:8000/api/v1/health/{endpoint}/", timeout=10
    ) as response:
        assert response.status == 200
assert demonstrate.delay("smoke").get(timeout=30)["value"] == "smoke"
assert demonstrate.delay(retry_once=True).get(timeout=30)["attempt"] == 2
failure = demonstrate.delay(fail=True)
try:
    failure.get(timeout=30)
except ValueError:
    pass
else:
    raise AssertionError("Expected task failure")
assert failure.state == "FAILURE"
with Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2) as client:
    previous = client.get("clipforge:beat:last_seen")
    deadline = time.monotonic() + 75
    while time.monotonic() < deadline:
        current = client.get("clipforge:beat:last_seen")
        if current and current != previous:
            break
        time.sleep(2)
    else:
        raise AssertionError("Beat did not produce a fresh heartbeat")
print("PASS: live, ready, queued execution, retry, failure and fresh Beat execution")
