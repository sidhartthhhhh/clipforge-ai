import json
import logging
import sys

from packages.logging.formatters import SafeJSONFormatter


def make_record(exc_info=None):
    return logging.LogRecord("test", logging.ERROR, "", 1, "token=secret", (), exc_info)


def test_log_timestamp_is_utc():
    record = make_record()
    record.created = 0
    assert json.loads(SafeJSONFormatter().format(record))["timestamp"] == (
        "1970-01-01T00:00:00+00:00"
    )


def test_traceback_has_locations_without_exception_text():
    try:
        raise ValueError("password=secret")
    except ValueError:
        output = SafeJSONFormatter().format(make_record(sys.exc_info()))

    data = json.loads(output)
    assert data["exception_type"] == "ValueError"
    assert data["traceback"][-1].endswith("test_traceback_has_locations_without_exception_text")
    assert "test_logging.py:" in data["traceback"][-1]
    assert "secret" not in output


def test_traceback_is_empty_without_exception():
    assert json.loads(SafeJSONFormatter().format(make_record()))["traceback"] == []
