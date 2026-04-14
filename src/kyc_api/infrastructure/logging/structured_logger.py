"""Structured logging with JSON output and contextual information.

Requirements: 6.1-6.8 - Structured logging with request context.
"""

from __future__ import annotations

import json
import logging
import threading
from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

# Context variables for request tracing (Requirements 6.1, 6.2, 6.3, 6.7)
request_id_var: ContextVar[str] = ContextVar("request_id", default="")
client_id_var: ContextVar[str] = ContextVar("client_id", default="")
correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="")
trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")
span_id_var: ContextVar[str] = ContextVar("span_id", default="")


@dataclass
class LogContext:
    """Structured log context with all required fields.
    
    Requirements: 6.1-6.6 - All required log fields.
    """
    
    timestamp: str
    level: str
    message: str
    request_id: str = ""
    client_id: str = ""
    correlation_id: str = ""
    thread_id: int = 0
    file_location: str = ""
    line_number: int = 0
    logger_name: str = ""
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    extra: Optional[dict[str, Any]] = None
    exception: Optional[str] = None


class StructuredFormatter(logging.Formatter):
    """JSON formatter with contextual information.
    
    Requirements: 6.8 - JSON format for machine parsing.
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON with context."""
        # Get timestamp in ISO 8601 format with UTC timezone (Requirement 6.6)
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # Build context from context variables
        context = LogContext(
            timestamp=timestamp,
            level=record.levelname,
            message=record.getMessage(),
            request_id=request_id_var.get(),
            client_id=client_id_var.get(),
            correlation_id=correlation_id_var.get(),
            thread_id=record.thread or threading.get_ident(),
            file_location=record.pathname,
            line_number=record.lineno,
            logger_name=record.name,
            trace_id=trace_id_var.get() or None,
            span_id=span_id_var.get() or None,
            extra=getattr(record, "extra", None),
        )
        
        # Add exception info if present
        if record.exc_info:
            context.exception = self.formatException(record.exc_info)
        
        # Convert to dict and remove None values for cleaner output
        log_dict = {k: v for k, v in asdict(context).items() if v is not None and v != ""}
        
        return json.dumps(log_dict, default=str)


class TextFormatter(logging.Formatter):
    """Human-readable text formatter for development.
    
    Provides a more readable format for local development while still
    including contextual information.
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as human-readable text."""
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        
        # Build context string
        context_parts = []
        if request_id := request_id_var.get():
            context_parts.append(f"req={request_id[:8]}")
        if correlation_id := correlation_id_var.get():
            context_parts.append(f"corr={correlation_id[:8]}")
        
        context_str = f" [{', '.join(context_parts)}]" if context_parts else ""
        
        # Format message
        message = f"{timestamp} {record.levelname:8s} {record.name}{context_str} - {record.getMessage()}"
        
        # Add extra data if present
        if extra := getattr(record, "extra", None):
            message += f" | {extra}"
        
        # Add exception if present
        if record.exc_info:
            message += f"\n{self.formatException(record.exc_info)}"
        
        return message


def get_formatter(format_type: str = "json") -> logging.Formatter:
    """Get appropriate formatter based on format type.
    
    Args:
        format_type: Either "json", "text", or "logcat"
        
    Returns:
        Configured formatter instance
    """
    format_lower = format_type.lower()
    if format_lower == "json":
        return StructuredFormatter()
    elif format_lower == "logcat":
        from kyc_api.infrastructure.logging.logcat_formatter import LogcatFormatter
        return LogcatFormatter()
    return TextFormatter()


def get_logger(name: str, level: int = logging.INFO, format_type: str = "text") -> logging.Logger:
    """Get a configured structured logger.
    
    Args:
        name: Logger name (typically __name__)
        level: Logging level
        format_type: Output format ("json" or "text")
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Only configure if no handlers exist
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(get_formatter(format_type))
        logger.addHandler(handler)
        logger.setLevel(level)
        # Prevent propagation to root logger to avoid duplicate logs
        logger.propagate = False
    
    return logger


def configure_root_logger(level: int = logging.INFO, format_type: str = "logcat") -> None:
    """Configure the root logger with structured formatting.
    
    Args:
        level: Logging level
        format_type: Output format ("json" or "text")
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Add new handler with structured formatter
    handler = logging.StreamHandler()
    handler.setFormatter(get_formatter(format_type))
    root_logger.addHandler(handler)


class LoggerAdapter(logging.LoggerAdapter):
    """Logger adapter that automatically includes extra context.
    
    Allows passing extra data to log calls that will be included
    in the structured output.
    """
    
    def process(self, msg: str, kwargs: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Process log message to include extra context."""
        # Merge adapter extra with call extra
        extra = {**self.extra, **kwargs.get("extra", {})} if self.extra else kwargs.get("extra", {})
        if extra:
            kwargs["extra"] = {"extra": extra}
        return msg, kwargs


def get_logger_with_context(name: str, **context: Any) -> LoggerAdapter:
    """Get a logger adapter with predefined context.
    
    Args:
        name: Logger name
        **context: Key-value pairs to include in all log messages
        
    Returns:
        Logger adapter with context
    """
    logger = get_logger(name)
    return LoggerAdapter(logger, context)
