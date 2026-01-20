"""
Structured logging configuration using structlog.

Provides JSON-formatted logs for production environments with
automatic context binding for request tracing.
"""

import logging
import sys
from contextvars import ContextVar
from typing import Any
from uuid import uuid4

import structlog
from structlog.types import Processor


# Context variable for request-scoped logging context
request_context: ContextVar[dict[str, Any]] = ContextVar("request_context", default={})


def add_request_context(
    logger: logging.Logger,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Add request context to log entries."""
    ctx = request_context.get()
    if ctx:
        event_dict.update(ctx)
    return event_dict


def configure_logging(log_level: str = "INFO", json_format: bool = True) -> None:
    """
    Configure structured logging for the application.
    
    Args:
        log_level: The logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        json_format: If True, output logs as JSON. If False, use console format.
    """
    # Shared processors for all log entries
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        add_request_context,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]
    
    if json_format:
        # Production: JSON formatting
        renderer: Processor = structlog.processors.JSONRenderer()
    else:
        # Development: Pretty console output
        renderer = structlog.dev.ConsoleRenderer(colors=True)
    
    structlog.configure(
        processors=[
            *shared_processors,
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=True,
    )
    
    # Also configure standard library logging for third-party libraries
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stderr,
        level=getattr(logging, log_level.upper()),
    )


def get_logger(name: str | None = None) -> structlog.BoundLogger:
    """
    Get a structured logger instance.
    
    Args:
        name: Optional logger name for identification.
        
    Returns:
        A bound structlog logger instance.
    """
    logger = structlog.get_logger()
    if name:
        logger = logger.bind(logger_name=name)
    return logger


def generate_request_id() -> str:
    """Generate a unique request ID for tracing."""
    return str(uuid4())[:8]


class LogContext:
    """
    Context manager for adding temporary context to logs.
    
    Usage:
        with LogContext(tool_name="get_patient_by_id", patient_id="P001"):
            logger.info("Processing request")
    """
    
    def __init__(self, **kwargs: Any) -> None:
        self.context = kwargs
        self.token = None
    
    def __enter__(self) -> "LogContext":
        current = request_context.get().copy()
        current.update(self.context)
        self.token = request_context.set(current)
        return self
    
    def __exit__(self, *args: Any) -> None:
        if self.token is not None:
            request_context.reset(self.token)
