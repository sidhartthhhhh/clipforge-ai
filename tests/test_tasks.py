from unittest.mock import patch

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError

from apps.automation.tasks import heartbeat


@pytest.mark.parametrize("error", [RedisConnectionError, RedisTimeoutError])
def test_heartbeat_retries_transient_redis_errors(error):
    with patch("apps.automation.tasks.Redis.from_url") as from_url:
        client = from_url.return_value.__enter__.return_value
        client.set.side_effect = [error("unavailable"), True]
        assert heartbeat.apply().get() == "heartbeat"
    assert client.set.call_count == 2


def test_heartbeat_retries_are_bounded():
    with patch("apps.automation.tasks.Redis.from_url") as from_url:
        client = from_url.return_value.__enter__.return_value
        client.set.side_effect = RedisConnectionError("unavailable")
        assert heartbeat.apply().failed()
    assert client.set.call_count == 4
