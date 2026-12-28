import logging
from uuid import uuid4

from celery import Task, shared_task
from django.conf import settings
from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError

from packages.logging.formatters import correlation_id

logger = logging.getLogger(__name__)


class CorrelatedTask(Task):
    # redis-py errors do not inherit from the builtin ConnectionError/TimeoutError.
    autoretry_for = (ConnectionError, RedisConnectionError, RedisTimeoutError)
    retry_backoff = True
    retry_jitter = True
    retry_backoff_max = 30
    max_retries = 3

    def apply_async(self, args=None, kwargs=None, **options):
        headers = dict(options.pop("headers", None) or {})
        headers.setdefault("correlation_id", correlation_id.get() or str(uuid4()))
        return super().apply_async(args=args, kwargs=kwargs, headers=headers, **options)

    def __call__(self, *args, **kwargs):
        value = (self.request.headers or {}).get("correlation_id", str(uuid4()))
        token = correlation_id.set(value)
        try:
            logger.info("task", extra={"event": "task_started"})
            return super().__call__(*args, **kwargs)
        finally:
            logger.info("task", extra={"event": "task_finished"})
            correlation_id.reset(token)


@shared_task(base=CorrelatedTask, bind=True)
def demonstrate(self, value: str = "foundation", fail: bool = False, retry_once: bool = False):
    if fail:
        raise ValueError("Deliberate demonstration failure")
    if retry_once and self.request.retries == 0:
        raise ConnectionError("Deliberate transient demonstration failure")
    return {"value": value, "attempt": self.request.retries + 1}


@shared_task(base=CorrelatedTask)
def heartbeat():
    from datetime import UTC, datetime

    with Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2) as client:
        client.set("clipforge:beat:last_seen", datetime.now(UTC).isoformat(), ex=120)
    return "heartbeat"
