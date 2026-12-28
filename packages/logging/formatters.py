import json
import logging
import traceback
from contextvars import ContextVar
from datetime import UTC, datetime

correlation_id: ContextVar[str] = ContextVar("correlation_id", default="")


def traceback_locations(record: logging.LogRecord) -> list[str]:
    # Code locations only: exception text and source lines may contain secrets or media text.
    if not record.exc_info or not record.exc_info[2]:
        return []
    frames = traceback.extract_tb(record.exc_info[2])[-20:]
    return [f"{frame.filename}:{frame.lineno} {frame.name}" for frame in frames]


class SafeJSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        # Allowlisted fields: arbitrary messages/exception strings can contain tokens or media text.
        return json.dumps(
            {
                "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "event": getattr(record, "event", "application_log"),
                "correlation_id": correlation_id.get(),
                "exception_type": record.exc_info[0].__name__
                if record.exc_info and record.exc_info[0]
                else None,
                "traceback": traceback_locations(record),
            }
        )
