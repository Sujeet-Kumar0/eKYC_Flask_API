"""Memory tracking utilities for monitoring memory usage per request.

Requirement 18.6: Track and log memory usage per request for monitoring.
"""

from __future__ import annotations

import gc
import logging
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from threading import Lock
from typing import Any, Generator, Optional

logger = logging.getLogger(__name__)


@dataclass
class MemorySnapshot:
    """Snapshot of memory usage at a point in time."""
    
    timestamp: float
    rss_bytes: int  # Resident Set Size
    vms_bytes: int  # Virtual Memory Size
    heap_bytes: Optional[int] = None  # Python heap (if tracemalloc enabled)
    gpu_bytes: Optional[int] = None  # GPU memory (if CUDA available)
    
    @property
    def rss_mb(self) -> float:
        """RSS in megabytes."""
        return self.rss_bytes / (1024 * 1024)
    
    @property
    def vms_mb(self) -> float:
        """VMS in megabytes."""
        return self.vms_bytes / (1024 * 1024)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for logging."""
        result = {
            "rss_mb": round(self.rss_mb, 2),
            "vms_mb": round(self.vms_mb, 2),
        }
        if self.heap_bytes is not None:
            result["heap_mb"] = round(self.heap_bytes / (1024 * 1024), 2)
        if self.gpu_bytes is not None:
            result["gpu_mb"] = round(self.gpu_bytes / (1024 * 1024), 2)
        return result


@dataclass
class MemoryDelta:
    """Change in memory between two snapshots."""
    
    before: MemorySnapshot
    after: MemorySnapshot
    duration_ms: float
    
    @property
    def rss_delta_bytes(self) -> int:
        """Change in RSS."""
        return self.after.rss_bytes - self.before.rss_bytes
    
    @property
    def rss_delta_mb(self) -> float:
        """Change in RSS in megabytes."""
        return self.rss_delta_bytes / (1024 * 1024)
    
    @property
    def vms_delta_bytes(self) -> int:
        """Change in VMS."""
        return self.after.vms_bytes - self.before.vms_bytes
    
    @property
    def gpu_delta_bytes(self) -> Optional[int]:
        """Change in GPU memory."""
        if self.before.gpu_bytes is None or self.after.gpu_bytes is None:
            return None
        return self.after.gpu_bytes - self.before.gpu_bytes
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for logging."""
        result = {
            "before": self.before.to_dict(),
            "after": self.after.to_dict(),
            "delta_rss_mb": round(self.rss_delta_mb, 2),
            "duration_ms": round(self.duration_ms, 2),
        }
        if self.gpu_delta_bytes is not None:
            result["delta_gpu_mb"] = round(self.gpu_delta_bytes / (1024 * 1024), 2)
        return result


class MemoryTracker:
    """Singleton for tracking memory usage across the application.
    
    Requirement 18.6: Track and log memory usage per request for monitoring.
    """
    
    _instance: Optional["MemoryTracker"] = None
    _lock: Lock = Lock()
    
    def __new__(cls) -> "MemoryTracker":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self) -> None:
        if self._initialized:
            return
        self._tracemalloc_enabled = False
        self._initialized = True
    
    def enable_tracemalloc(self) -> None:
        """Enable Python memory tracing for detailed heap tracking."""
        try:
            import tracemalloc
            if not tracemalloc.is_tracing():
                tracemalloc.start()
                self._tracemalloc_enabled = True
                logger.info("tracemalloc enabled for detailed memory tracking")
        except Exception as e:
            logger.warning(f"Failed to enable tracemalloc: {e}")
    
    def take_snapshot(self) -> MemorySnapshot:
        """Take a snapshot of current memory usage."""
        import psutil
        
        process = psutil.Process(os.getpid())
        mem_info = process.memory_info()
        
        # Get heap size if tracemalloc is enabled
        heap_bytes = None
        if self._tracemalloc_enabled:
            try:
                import tracemalloc
                current, peak = tracemalloc.get_traced_memory()
                heap_bytes = current
            except Exception:
                pass
        
        # Get GPU memory if available
        gpu_bytes = None
        try:
            import torch
            if torch.cuda.is_available():
                gpu_bytes = torch.cuda.memory_allocated()
        except ImportError:
            pass
        except Exception:
            pass
        
        return MemorySnapshot(
            timestamp=time.time(),
            rss_bytes=mem_info.rss,
            vms_bytes=mem_info.vms,
            heap_bytes=heap_bytes,
            gpu_bytes=gpu_bytes,
        )
    
    def log_snapshot(
        self,
        label: str = "memory_snapshot",
        extra: Optional[dict[str, Any]] = None,
    ) -> MemorySnapshot:
        """Take and log a memory snapshot.
        
        Args:
            label: Label for the log entry
            extra: Additional context to include in log
            
        Returns:
            The memory snapshot
        """
        snapshot = self.take_snapshot()
        log_extra = {"memory": snapshot.to_dict()}
        if extra:
            log_extra.update(extra)
        
        logger.info(label, extra=log_extra)
        return snapshot


    def measure_delta(
        self,
        before: MemorySnapshot,
        after: Optional[MemorySnapshot] = None,
    ) -> MemoryDelta:
        """Calculate memory delta between two snapshots.
        
        Args:
            before: Starting snapshot
            after: Ending snapshot (takes new snapshot if None)
            
        Returns:
            MemoryDelta with before/after comparison
        """
        if after is None:
            after = self.take_snapshot()
        
        duration_ms = (after.timestamp - before.timestamp) * 1000
        return MemoryDelta(before=before, after=after, duration_ms=duration_ms)


@contextmanager
def RequestMemoryContext(
    request_id: Optional[str] = None,
    operation: Optional[str] = None,
    log_threshold_mb: float = 10.0,
    force_gc: bool = True,
) -> Generator[MemoryTracker, None, None]:
    """Context manager for tracking memory usage during a request.
    
    Requirement 18.6: Track and log memory usage per request for monitoring.
    
    Args:
        request_id: Optional request ID for correlation
        operation: Optional operation name for logging
        log_threshold_mb: Only log if delta exceeds this threshold
        force_gc: Whether to force garbage collection after request
        
    Yields:
        MemoryTracker instance
        
    Example:
        with RequestMemoryContext(request_id="abc123", operation="aadhaar_ocr") as tracker:
            # Process request
            result = process_aadhaar(image)
            # Memory delta logged automatically on exit
    """
    tracker = MemoryTracker()
    before = tracker.take_snapshot()
    
    extra_context = {}
    if request_id:
        extra_context["request_id"] = request_id
    if operation:
        extra_context["operation"] = operation
    
    logger.debug(
        "request_memory_start",
        extra={"memory": before.to_dict(), **extra_context},
    )
    
    try:
        yield tracker
    finally:
        # Force garbage collection before measuring
        if force_gc:
            gc.collect()
        
        after = tracker.take_snapshot()
        delta = tracker.measure_delta(before, after)
        
        # Log if delta exceeds threshold or always at debug level
        log_data = {
            "memory_delta": delta.to_dict(),
            **extra_context,
        }
        
        if abs(delta.rss_delta_mb) >= log_threshold_mb:
            logger.warning("request_memory_high_delta", extra=log_data)
        else:
            logger.info("request_memory_complete", extra=log_data)
