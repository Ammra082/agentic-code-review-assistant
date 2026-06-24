"""Structured logging setup using structlog with rich console output."""
from __future__ import annotations

import logging
import sys

import structlog

from app.utils.config import settings


def configure_logging() -> None:
    """Configure structlog and stdlib logging for the application."""
    log_level = getattr(logging, settings.log_level, logging.INFO)

    # Configure stdlib root logger
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Silence noisy libraries
    for noisy in ("httpx", "httpcore", "urllib3", "git"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

def websocket_broadcaster_processor(logger, log_method, event_dict):
    """Intercept logs, format them, and send to active WebSockets."""
    job_id = event_dict.get("job_id")
    if job_id:
        # We import locally to avoid circular imports during app startup
        try:
            from app.api.websockets import broadcast_log
            
            level = event_dict.get("level", "info").upper()
            event = event_dict.get("event", "")
            
            extras = []
            for k, v in event_dict.items():
                if k not in ("job_id", "level", "event", "timestamp"):
                    extras.append(f"{k}={v}")
                    
            extra_str = f" [{', '.join(extras)}]" if extras else ""
            msg = f"> [{level}] {event}{extra_str}\n"
            
            broadcast_log(job_id, msg)
        except Exception:
            pass  # Fail gracefully if websockets aren't ready
            
    return event_dict


    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            websocket_broadcaster_processor,
            structlog.dev.ConsoleRenderer(colors=True),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = __name__) -> structlog.BoundLogger:
    """Return a bound structlog logger for the given module name."""
    return structlog.get_logger(name)
