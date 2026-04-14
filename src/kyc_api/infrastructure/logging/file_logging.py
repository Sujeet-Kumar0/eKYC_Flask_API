"""Crash-safe file logging service with rotation and async support.

Requirements: 6.9-6.16 - File persistence, rotation, crash safety.
"""

from __future__ import annotations

import atexit
import logging
import shutil
import signal
import sys
import threading
from logging.handlers import QueueHandler, QueueListener, TimedRotatingFileHandler
from pathlib import Path
from queue import Queue
from typing import TYPE_CHECKING, Optional

from kyc_api.infrastructure.logging.structured_logger import StructuredFormatter

if TYPE_CHECKING:
    from kyc_api.infrastructure.config.settings import Settings

logger = logging.getLogger(__name__)


class CrashSafeFileHandler(TimedRotatingFileHandler):
    """File handler with immediate flush for crash safety.
    
    Requirements: 6.13, 6.16 - Immediate flush for critical levels.
    
    Ensures logs are written to disk immediately for critical levels
    and configurable flush levels.
    """
    
    CRITICAL_LEVELS = {logging.ERROR, logging.CRITICAL}
    
    def __init__(
        self,
        filename: str,
        when: str = "midnight",
        interval: int = 1,
        backupCount: int = 30,
        encoding: Optional[str] = "utf-8",
        delay: bool = False,
        utc: bool = True,
        flush_level: int = logging.INFO,
    ):
        """Initialize crash-safe file handler.
        
        Args:
            filename: Log file path
            when: Rotation interval type (midnight, H, D, etc.)
            interval: Rotation interval
            backupCount: Number of backup files to keep
            encoding: File encoding
            delay: Delay file opening until first emit
            utc: Use UTC for rotation time
            flush_level: Minimum level for immediate flush
        """
        super().__init__(
            filename=filename,
            when=when,
            interval=interval,
            backupCount=backupCount,
            encoding=encoding,
            delay=delay,
            utc=utc,
        )
        self._flush_level = flush_level
    
    def emit(self, record: logging.LogRecord) -> None:
        """Emit a record with immediate flush for critical levels.
        
        Requirements: 6.13, 6.16 - Immediate flush for INFO+ and critical levels.
        """
        try:
            super().emit(record)
            
            # Immediate flush for configured level or critical levels
            if record.levelno >= self._flush_level or record.levelno in self.CRITICAL_LEVELS:
                self.flush()
        except Exception:
            self.handleError(record)


class FileLoggingService:
    """Singleton service for file-based logging with rotation and crash safety.
    
    Requirements: 6.9-6.16 - Complete file logging implementation.
    """
    
    _instance: Optional["FileLoggingService"] = None
    _lock: threading.Lock = threading.Lock()
    
    def __new__(cls) -> "FileLoggingService":
        """Singleton pattern for file logging service."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def initialize(self, config: "Settings") -> None:
        """Initialize file logging with configuration.
        
        Args:
            config: Application settings
        """
        if self._initialized:
            return
        
        self._log_folder = Path(config.log_folder)
        self._log_folder.mkdir(parents=True, exist_ok=True)
        self._log_file = self._log_folder / "app.log"
        self._backup_count = config.log_retention_days
        self._temp_folder = Path(config.temp_folder)
        self._temp_folder.mkdir(parents=True, exist_ok=True)
        
        # Create async logging queue (Requirement 6.12)
        self._log_queue: Queue[logging.LogRecord] = Queue()
        
        # Create crash-safe file handler with time-based rotation
        # Requirements: 6.9, 6.10, 6.13, 6.16
        self._file_handler = CrashSafeFileHandler(
            filename=str(self._log_file),
            when="midnight",
            backupCount=self._backup_count,
            flush_level=logging.INFO,  # Flush INFO and above immediately
        )
        self._file_handler.setLevel(logging.DEBUG)
        self._file_handler.setFormatter(StructuredFormatter())
        
        # Create queue listener for async logging (Requirement 6.12)
        self._queue_listener = QueueListener(
            self._log_queue,
            self._file_handler,
            respect_handler_level=True,
        )
        self._queue_listener.start()
        
        # Register signal handlers for graceful shutdown (Requirements 6.14, 6.15)
        self._register_signal_handlers()
        
        # Register cleanup with atexit as fallback
        atexit.register(self.shutdown)
        
        self._initialized = True
        logger.info(
            f"File logging initialized: {self._log_file}, "
            f"retention={self._backup_count} days"
        )
    
    def _register_signal_handlers(self) -> None:
        """Register signal handlers for graceful log flushing on termination.
        
        Requirements: 6.14, 6.15 - Signal handlers for log persistence.
        """
        def graceful_shutdown(signum: int, frame: object) -> None:
            """Handle termination signals by flushing logs before exit."""
            logger.info(f"Received signal {signum}, flushing logs before shutdown")
            self.shutdown()
            sys.exit(0)
        
        # Register handlers for common termination signals
        try:
            signal.signal(signal.SIGTERM, graceful_shutdown)
            signal.signal(signal.SIGINT, graceful_shutdown)
            
            # SIGHUP for log rotation trigger (Unix only)
            if hasattr(signal, "SIGHUP"):
                signal.signal(
                    signal.SIGHUP,
                    lambda s, f: self._file_handler.doRollover() if self._file_handler else None,
                )
        except (ValueError, OSError):
            # Signal handling may fail in some environments (e.g., threads)
            logger.warning("Could not register signal handlers for graceful shutdown")
    
    def get_queue_handler(self) -> QueueHandler:
        """Get queue handler for async logging.
        
        Returns:
            QueueHandler connected to the logging queue
        """
        if not self._initialized:
            raise RuntimeError("FileLoggingService not initialized")
        return QueueHandler(self._log_queue)
    
    def add_to_logger(self, logger_instance: logging.Logger) -> None:
        """Add file logging to an existing logger.
        
        Args:
            logger_instance: Logger to add file handler to
        """
        if not self._initialized:
            raise RuntimeError("FileLoggingService not initialized")
        
        queue_handler = self.get_queue_handler()
        queue_handler.setLevel(logging.DEBUG)
        logger_instance.addHandler(queue_handler)
    
    def flush_all(self) -> None:
        """Force flush all pending log entries to disk.
        
        Requirement: 6.13 - Flush log buffers.
        """
        if hasattr(self, "_file_handler") and self._file_handler:
            self._file_handler.flush()
    
    def download_logs_as_zip(self) -> Path:
        """Create ZIP archive of log files for download.
        
        Requirement: 6.11 - Download logs as ZIP archive.
        
        Returns:
            Path to the created ZIP file
        """
        if not self._initialized:
            raise RuntimeError("FileLoggingService not initialized")
        
        # Flush pending logs before creating archive
        self.flush_all()
        
        # Create ZIP archive
        zip_path = self._temp_folder / "logs"
        shutil.make_archive(str(zip_path), "zip", str(self._log_folder))
        
        return zip_path.with_suffix(".zip")
    
    def get_log_files(self) -> list[Path]:
        """Get list of all log files.
        
        Returns:
            List of log file paths
        """
        if not self._initialized:
            return []
        return list(self._log_folder.glob("*.log*"))
    
    def shutdown(self) -> None:
        """Gracefully shutdown logging, ensuring all logs are flushed.
        
        Requirement: 6.14 - Graceful shutdown with log flushing.
        """
        if not self._initialized:
            return
        
        try:
            if hasattr(self, "_queue_listener") and self._queue_listener:
                # Stop the queue listener (this flushes pending messages)
                self._queue_listener.stop()
                self._queue_listener = None
            
            if hasattr(self, "_file_handler") and self._file_handler:
                # Final flush and close
                self._file_handler.flush()
                self._file_handler.close()
                self._file_handler = None
            
            self._initialized = False
            
        except Exception as e:
            # Log to stderr as logging may be broken
            print(f"Error during logging shutdown: {e}", file=sys.stderr)
    
    def is_ready(self) -> bool:
        """Check if file logging service is operational."""
        return self._initialized


def get_file_logging_service() -> FileLoggingService:
    """Get the file logging service singleton."""
    return FileLoggingService()


def configure_file_logging(config: "Settings") -> FileLoggingService:
    """Configure and return the file logging service.
    
    Args:
        config: Application settings
        
    Returns:
        Configured FileLoggingService instance
    """
    service = get_file_logging_service()
    service.initialize(config)
    return service
