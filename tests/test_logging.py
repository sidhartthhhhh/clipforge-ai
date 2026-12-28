import json
import logging

from packages.logging.formatters import SafeJSONFormatter


def make_record(exc_info=None):
    return logging.LogRecord("test", logging.ERROR, "", 1, "token=secret", (), exc_info)


def test_log_timestamp_is_utc():
    record = make_record()
    record.created = 0
    assert json.loads(SafeJSONFormatter().format(record))["timestamp"] == (
        "1970-01-01T00:00:00+00:00"
    )
