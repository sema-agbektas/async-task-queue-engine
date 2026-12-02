import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime

task_id_var: ContextVar[str | None] = ContextVar("task_id", default=None)
worker_id_var: ContextVar[str | None] = ContextVar("worker_id", default=None)
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log = {
            "time": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "task_id": task_id_var.get(),
            "worker_id": worker_id_var.get(),
            "request_id": request_id_var.get(),
        }
        for key in ("duration_ms","retry_count","method","path","status_code"):
            if hasattr(record, key):
                log[key] = getattr(record, key)
        if record.exc_info:
            log["exception"] = self.formatException(record.exc_info)
        return json.dumps(log, ensure_ascii=False)


def setup_logging():
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)