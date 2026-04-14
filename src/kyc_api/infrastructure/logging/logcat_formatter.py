"""Android logcat-style log formatter.

Requirements: 4.1-4.9 - Enhanced log format matching Android logcat style.

Format: TIMESTAMP PID-TID TAG CONTEXT LEVEL MESSAGE
Example: 2026-01-29 23:41:06.172 17803-18909 AadhaarExtractor kyc_api.use_cases.extract I req:[abc123] Processing
"""

from __future__ import annotations

import logging
import os
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from kyc_api.infrastructure.logging.structured_logger import (
    correlation_id_var,
    request_id_var,
)


@dataclass
class LogcatConfig:
    """Configuration for logcat-style formatting.
    
    Requirements: 4.4, 4.5, 4.9 - Configurable field widths.
    """
    
    tag_width: int = 20
    """Fixed width for tag field (logger name/component)."""
    
    context_width: int = 35
    """Fixed width for context field (module path)."""
    
    include_pid: bool = True
    """Include process ID in output."""
    
    include_tid: bool = True
    """Include thread ID in output."""
    
    level_chars: dict[str, str] = field(default_factory=lambda: {
        "DEBUG": "D",
        "INFO": "I",
        "WARNING": "W",
        "ERROR": "E",
        "CRITICAL": "C",
    })
    """Single character level mapping."""


class LogcatFormatter(logging.Formatter):
    """Android logcat-style formatter.
    
    Requirements: 4.1-4.8 - Logcat format implementation.
    
    Format: TIMESTAMP PID-TID TAG CONTEXT LEVEL MESSAGE
    
    Example output:
    2026-01-29 23:41:06.172 17803-18909 AadhaarExtractor         kyc_api.use_cases.extract            I  req:[abc123] Processing front image
    2026-01-29 23:41:06.250 17803-18909 OCRAdapter               kyc_api.infra.ocr                    D  req:[abc123] GCP Vision call completed
    """
    
    def __init__(self, config: LogcatConfig | None = None):
        """Initialize formatter with configuration.
        
        Args:
            config: Logcat formatting configuration
        """
        super().__init__()
        self.config = config or LogcatConfig()
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record in logcat style.
        
        Requirements: 4.1, 4.2, 4.3, 4.6, 4.7
        
        Args:
            record: Log record to format
            
        Returns:
            Formatted log string
        """
        # Timestamp with millisecond precision (Requirement 4.2)
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        
        # PID and TID (Requirement 4.3)
        pid = os.getpid()
        tid = record.thread or threading.get_ident()
        pid_tid = f"{pid}-{tid}" if self.config.include_pid and self.config.include_tid else ""
        
        # Tag - logger name truncated/padded to fixed width (Requirement 4.4)
        tag = self._format_tag(record.name)
        
        # Context - module path (Requirement 4.5)
        context = self._format_context(record)
        
        # Level - single character (Requirement 4.6)
        level = self.config.level_chars.get(record.levelname, "?")
        
        # Message with correlation prefix (Requirement 4.7)
        message = self._format_message(record)
        
        # Assemble final format (Requirement 4.1)
        return f"{timestamp} {pid_tid:12s} {tag} {context} {level}  {message}"
    
    def _format_tag(self, logger_name: str) -> str:
        """Format tag field with fixed width.
        
        Args:
            logger_name: Full logger name
            
        Returns:
            Fixed-width tag string
        """
        # Extract last component of logger name as tag
        parts = logger_name.split(".")
        tag = parts[-1] if parts else logger_name
        
        # Truncate or pad to fixed width
        if len(tag) > self.config.tag_width:
            tag = tag[: self.config.tag_width - 1] + "…"
        
        return tag.ljust(self.config.tag_width)
    
    def _format_context(self, record: logging.LogRecord) -> str:
        """Format context field with module path.
        
        Args:
            record: Log record
            
        Returns:
            Fixed-width context string
        """
        # Build context from module path
        module = record.module or ""
        
        # Try to build a meaningful context path
        if record.pathname:
            # Extract relative path from src/
            path = record.pathname
            if "src/" in path:
                path = path.split("src/", 1)[1]
            elif "kyc_api/" in path:
                path = path.split("kyc_api/", 1)[1]
            
            # Convert path to dotted notation
            context = path.replace("/", ".").replace(".py", "")
        else:
            context = module
        
        # Truncate or pad to fixed width
        if len(context) > self.config.context_width:
            context = "…" + context[-(self.config.context_width - 1) :]
        
        return context.ljust(self.config.context_width)
    
    def _format_message(self, record: logging.LogRecord) -> str:
        """Format message with correlation prefix.
        
        Args:
            record: Log record
            
        Returns:
            Message with optional correlation prefix
        """
        # Build correlation prefix
        prefix_parts = []
        
        if req_id := request_id_var.get():
            prefix_parts.append(f"req:[{req_id[:8]}]")
        elif corr_id := correlation_id_var.get():
            prefix_parts.append(f"corr:[{corr_id[:8]}]")
        
        prefix = " ".join(prefix_parts)
        message = record.getMessage()
        
        # Add extra data if present
        if extra := getattr(record, "extra", None):
            if isinstance(extra, dict) and extra.get("extra"):
                message += f" | {extra['extra']}"
            elif extra:
                message += f" | {extra}"
        
        # Add exception if present
        if record.exc_info:
            message += f"\n{self.formatException(record.exc_info)}"
        
        if prefix:
            return f"{prefix} {message}"
        return message


def get_logcat_formatter(
    tag_width: int = 20,
    context_width: int = 35,
) -> LogcatFormatter:
    """Get a configured logcat formatter.
    
    Args:
        tag_width: Width for tag field
        context_width: Width for context field
        
    Returns:
        Configured LogcatFormatter instance
    """
    config = LogcatConfig(tag_width=tag_width, context_width=context_width)
    return LogcatFormatter(config)
