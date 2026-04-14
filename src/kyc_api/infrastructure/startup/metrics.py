"""Startup metrics tracking.

Tracks and logs startup time and memory usage.

Requirements: 19.10, 19.11 - Startup metrics logging.
"""

from __future__ import annotations

import gc
import os
import time
from dataclasses import dataclass, field
from typing import Any, Optional

from kyc_api.infrastructure.logging.structured_logger import get_logger

logger = get_logger(__name__)


@dataclass
class StartupMetrics:
    """Metrics collected during application startup.
    
    Requirements: 19.10, 19.11 - Track startup time and memory.
    """
    
    start_time: float = field(default_factory=time.perf_counter)
    end_time: Optional[float] = None
    
    # Memory metrics (in MB)
    initial_memory_mb: float = 0.0
    final_memory_mb: float = 0.0
    peak_memory_mb: float = 0.0
    
    # Component load times (in ms)
    model_load_times: dict[str, float] = field(default_factory=dict)
    service_init_times: dict[str, float] = field(default_factory=dict)
    
    @property
    def total_startup_time_ms(self) -> float:
        """Get total startup time in milliseconds."""
        if self.end_time is None:
            return (time.perf_counter() - self.start_time) * 1000
        return (self.end_time - self.start_time) * 1000
    
    @property
    def memory_increase_mb(self) -> float:
        """Get memory increase during startup."""
        return self.final_memory_mb - self.initial_memory_mb
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for logging."""
        return {
            "total_startup_time_ms": round(self.total_startup_time_ms, 2),
            "initial_memory_mb": round(self.initial_memory_mb, 2),
            "final_memory_mb": round(self.final_memory_mb, 2),
            "peak_memory_mb": round(self.peak_memory_mb, 2),
            "memory_increase_mb": round(self.memory_increase_mb, 2),
            "model_load_times_ms": {
                k: round(v, 2) for k, v in self.model_load_times.items()
            },
            "service_init_times_ms": {
                k: round(v, 2) for k, v in self.service_init_times.items()
            },
        }


class StartupTracker:
    """Tracks startup metrics.
    
    Requirements: 19.10, 19.11 - Startup metrics tracking.
    """
    
    def __init__(self) -> None:
        """Initialize startup tracker."""
        self._metrics = StartupMetrics()
        self._metrics.initial_memory_mb = self._get_memory_mb()
    
    @staticmethod
    def _get_memory_mb() -> float:
        """Get current memory usage in MB."""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            return process.memory_info().rss / (1024 * 1024)
        except ImportError:
            # Fallback to resource module on Unix
            try:
                import resource
                return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
            except (ImportError, AttributeError):
                return 0.0
    
    def record_model_load(self, model_name: str, duration_ms: float) -> None:
        """Record model load time.
        
        Args:
            model_name: Name of the model
            duration_ms: Load time in milliseconds
        """
        self._metrics.model_load_times[model_name] = duration_ms
        
        # Update peak memory
        current_memory = self._get_memory_mb()
        if current_memory > self._metrics.peak_memory_mb:
            self._metrics.peak_memory_mb = current_memory
    
    def record_service_init(self, service_name: str, duration_ms: float) -> None:
        """Record service initialization time.
        
        Args:
            service_name: Name of the service
            duration_ms: Initialization time in milliseconds
        """
        self._metrics.service_init_times[service_name] = duration_ms
    
    def start_timing(self, name: str) -> "TimingContext":
        """Start timing a component.
        
        Args:
            name: Component name
            
        Returns:
            Context manager for timing
        """
        return TimingContext(self, name)
    
    def complete(self) -> StartupMetrics:
        """Mark startup as complete and return metrics.
        
        Returns:
            Complete startup metrics
        """
        self._metrics.end_time = time.perf_counter()
        self._metrics.final_memory_mb = self._get_memory_mb()
        
        # Ensure peak is at least final
        if self._metrics.final_memory_mb > self._metrics.peak_memory_mb:
            self._metrics.peak_memory_mb = self._metrics.final_memory_mb
        
        # Force garbage collection to get accurate memory
        gc.collect()
        
        return self._metrics
    
    def log_metrics(self) -> None:
        """Log startup metrics.
        
        Requirement 19.10, 19.11: Log startup time and memory.
        """
        metrics = self.complete()
        
        logger.info(
            "Application startup completed",
            extra={"extra": metrics.to_dict()}
        )
        
        # Log individual model load times
        if metrics.model_load_times:
            total_model_time = sum(metrics.model_load_times.values())
            logger.info(
                f"Model loading completed in {total_model_time:.2f}ms",
                extra={"extra": {"model_load_times": metrics.model_load_times}}
            )
        
        # Log memory usage
        logger.info(
            f"Memory usage: {metrics.final_memory_mb:.2f}MB "
            f"(+{metrics.memory_increase_mb:.2f}MB during startup)",
            extra={
                "extra": {
                    "initial_mb": metrics.initial_memory_mb,
                    "final_mb": metrics.final_memory_mb,
                    "peak_mb": metrics.peak_memory_mb,
                }
            }
        )
    
    def get_metrics(self) -> StartupMetrics:
        """Get current metrics without completing."""
        return self._metrics


class TimingContext:
    """Context manager for timing operations."""
    
    def __init__(self, tracker: StartupTracker, name: str):
        """Initialize timing context.
        
        Args:
            tracker: Parent startup tracker
            name: Component name
        """
        self._tracker = tracker
        self._name = name
        self._start: float = 0.0
    
    def __enter__(self) -> "TimingContext":
        """Start timing."""
        self._start = time.perf_counter()
        return self
    
    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Stop timing and record."""
        duration_ms = (time.perf_counter() - self._start) * 1000
        self._tracker.record_service_init(self._name, duration_ms)


# Global tracker instance
_startup_tracker: Optional[StartupTracker] = None


def get_startup_tracker() -> StartupTracker:
    """Get the global startup tracker instance."""
    global _startup_tracker
    if _startup_tracker is None:
        _startup_tracker = StartupTracker()
    return _startup_tracker


def reset_startup_tracker() -> StartupTracker:
    """Reset and return a new startup tracker."""
    global _startup_tracker
    _startup_tracker = StartupTracker()
    return _startup_tracker
