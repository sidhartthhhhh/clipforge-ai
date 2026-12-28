import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime

correlation_id: ContextVar[str] = ContextVar("correlation_id", default="")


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
            }
        )
