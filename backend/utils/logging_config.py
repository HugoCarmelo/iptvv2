"""
Logging structuré — 1 ligne par event, parseable.
Format : timestamp | level | module | message | context_json

Exemple :
2026-06-23 11:00:01 | INFO  | proxy_hls | m3u8_fetched | {"stream_id": 137, "redirects": 1}
"""

import logging
import json
import sys


class StructuredFormatter(logging.Formatter):
    """Formatte chaque log en 1 ligne parseable avec context JSON."""

    def format(self, record: logging.LogRecord) -> str:
        ts = self.formatTime(record, datefmt="%Y-%m-%d %H:%M:%S")
        level = record.levelname.ljust(5)
        module = record.name
        message = record.getMessage()

        # context_json : dict optionnel passé via extra={"context": {...}}
        context = getattr(record, "context", {})
        try:
            context_json = json.dumps(context, ensure_ascii=False, default=str)
        except (TypeError, ValueError):
            context_json = "{}"

        line = f"{ts} | {level} | {module} | {message} | {context_json}"

        # Stacktrace éventuelle sur ligne(s) suivante(s) (uniquement si exc_info)
        if record.exc_info:
            line += "\n" + self.formatException(record.exc_info)
        return line


def setup_logging(level: str = "INFO") -> None:
    """Configure le root logger avec le formatter structuré."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(StructuredFormatter())

    root = logging.getLogger()
    root.handlers.clear()          # évite les doublons (uvicorn --reload)
    root.addHandler(handler)
    root.setLevel(level.upper())

    # Aligne les loggers uvicorn sur notre format
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        lg = logging.getLogger(name)
        lg.handlers.clear()
        lg.propagate = True        # délègue au root (notre formatter)

    logging.getLogger("api").info(
        "logging_configured", extra={"context": {"level": level.upper()}}
    )
