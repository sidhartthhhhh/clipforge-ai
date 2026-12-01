import os

from redis import Redis

with Redis.from_url(os.environ["REDIS_URL"], socket_connect_timeout=2, socket_timeout=2) as client:
    if not client.exists("clipforge:beat:last_seen"):
        raise SystemExit("Scheduled heartbeat missing")
