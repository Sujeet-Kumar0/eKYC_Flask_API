"""Metrics emitter for observability.

Requirements: 7.1-7.4, 10.5 - Metrics emission for latency, memory, requests.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Generator, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class MetricValue:
    """A single metric value with timestamp."""
    
    name: str
    value: float
    timestamp: float
    tags: Dict[str, str] = field(default_factory=dict)
    unit: str = ""


@dataclass
class LatencyMetric:
    """Latency metric with timing information."""
    
    endpoint: str
    duration_ms: float
    status_code: int
    timestamp: float
    model_inference_ms: Optional[float] = None


@dataclass
class MemoryMetric:
    """Memory usage metric."""
    
    rss_mb: float
    vms_mb: float
    timestamp: float
    request_id: Optional[str] = None


class MetricsEmitter:
    """Metrics emitter for application observability.
    
    Requirements: 7.1-7.4, 10.5 - Comprehensive metrics emission.
    
    This class collects and emits metrics for:
    - Request latency per endpoint
    - Memory usage
    - Model inference time
    - Request counts by endpoint and status
    """
    
    _instance: Optional["MetricsEmitter"] = None
    _lock: threading.Lock = threading.Lock()
    
    def __new__(cls) -> "MetricsEmitter":
        """Singleton pattern for metrics emitter."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self) -> None:
        """Initialize metrics emitter."""
        if self._initialized:
            return
        
        self._latency_metrics: List[LatencyMetric] = []
        self._memory_metrics: List[MemoryMetric] = []
        self._request_counts: Dict[str, Dict[int, int]] = defaultdict(lambda: defaultdict(int))
        self._model_inference_times: Dict[str, List[float]] = defaultdict(list)
        self._custom_metrics: List[MetricValue] = []
        self._handlers: List[Callable[[MetricValue], None]] = []
        self._metrics_lock = threading.Lock()
        self._initialized = True
    
    def record_latency(
        self,
        endpoint: str,
        duration_ms: float,
        status_code: int,
        model_inference_ms: Optional[float] = None,
    ) -> None:
        """Record request latency metric.
        
        Requirement: 7.1 - Emit latency metrics for each API endpoint.
        
        Args:
            endpoint: API endpoint path
            duration_ms: Total request duration in milliseconds
            status_code: HTTP response status code
            model_inference_ms: Optional model inference time in milliseconds
        """
        metric = LatencyMetric(
            endpoint=endpoint,
            duration_ms=duration_ms,
            status_code=status_code,
            timestamp=time.time(),
            model_inference_ms=model_inference_ms,
        )
        
        with self._metrics_lock:
            self._latency_metrics.append(metric)
            self._request_counts[endpoint][status_code] += 1
        
        # Emit to handlers
        self._emit(MetricValue(
            name="request_latency_ms",
            value=duration_ms,
            timestamp=metric.timestamp,
            tags={"endpoint": endpoint, "status_code": str(status_code)},
            unit="milliseconds",
        ))
        
        if model_inference_ms is not None:
            self._emit(MetricValue(
                name="model_inference_ms",
                value=model_inference_ms,
                timestamp=metric.timestamp,
                tags={"endpoint": endpoint},
                unit="milliseconds",
            ))
        
        logger.debug(
            f"Recorded latency: {endpoint} {duration_ms:.2f}ms (status={status_code})",
            extra={"endpoint": endpoint, "duration_ms": duration_ms},
        )
    
    def record_memory(self, request_id: Optional[str] = None) -> MemoryMetric:
        """Record current memory usage.
        
        Requirement: 7.2 - Emit memory usage metrics.
        
        Args:
            request_id: Optional request ID for correlation
            
        Returns:
            MemoryMetric with current memory usage
        """
        try:
            import psutil
            process = psutil.Process(os.getpid())
            memory_info = process.memory_info()
            
            rss_mb = memory_info.rss / (1024 * 1024)
            vms_mb = memory_info.vms / (1024 * 1024)
        except ImportError:
            # psutil not available, use basic memory info
            rss_mb = 0.0
            vms_mb = 0.0
        
        metric = MemoryMetric(
            rss_mb=rss_mb,
            vms_mb=vms_mb,
            timestamp=time.time(),
            request_id=request_id,
        )
        
        with self._metrics_lock:
            self._memory_metrics.append(metric)
        
        self._emit(MetricValue(
            name="memory_rss_mb",
            value=rss_mb,
            timestamp=metric.timestamp,
            tags={"request_id": request_id or ""},
            unit="megabytes",
        ))
        
        return metric
    
    def record_model_inference(self, model_name: str, duration_ms: float) -> None:
        """Record model inference time.
        
        Requirement: 7.3, 10.5 - Emit model inference time metrics.
        
        Args:
            model_name: Name of the ML model
            duration_ms: Inference duration in milliseconds
        """
        with self._metrics_lock:
            self._model_inference_times[model_name].append(duration_ms)
        
        self._emit(MetricValue(
            name="model_inference_time_ms",
            value=duration_ms,
            timestamp=time.time(),
            tags={"model": model_name},
            unit="milliseconds",
        ))
        
        logger.debug(
            f"Recorded model inference: {model_name} {duration_ms:.2f}ms",
            extra={"model": model_name, "duration_ms": duration_ms},
        )
    
    def record_request_count(self, endpoint: str, status_code: int) -> None:
        """Record request count.
        
        Requirement: 7.4 - Emit request count metrics by endpoint and status.
        
        Args:
            endpoint: API endpoint path
            status_code: HTTP response status code
        """
        with self._metrics_lock:
            self._request_counts[endpoint][status_code] += 1
        
        self._emit(MetricValue(
            name="request_count",
            value=1,
            timestamp=time.time(),
            tags={"endpoint": endpoint, "status_code": str(status_code)},
            unit="count",
        ))
    
    def record_custom(
        self,
        name: str,
        value: float,
        tags: Optional[Dict[str, str]] = None,
        unit: str = "",
    ) -> None:
        """Record a custom metric.
        
        Args:
            name: Metric name
            value: Metric value
            tags: Optional tags for the metric
            unit: Unit of measurement
        """
        metric = MetricValue(
            name=name,
            value=value,
            timestamp=time.time(),
            tags=tags or {},
            unit=unit,
        )
        
        with self._metrics_lock:
            self._custom_metrics.append(metric)
        
        self._emit(metric)
    
    @contextmanager
    def measure_latency(
        self,
        endpoint: str,
        status_code_getter: Optional[Callable[[], int]] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """Context manager to measure request latency.
        
        Args:
            endpoint: API endpoint path
            status_code_getter: Optional callable to get status code after request
            
        Yields:
            Dictionary to store model inference time
        """
        context: Dict[str, Any] = {"model_inference_ms": None}
        start_time = time.perf_counter()
        
        try:
            yield context
        finally:
            duration_ms = (time.perf_counter() - start_time) * 1000
            status_code = status_code_getter() if status_code_getter else 200
            
            self.record_latency(
                endpoint=endpoint,
                duration_ms=duration_ms,
                status_code=status_code,
                model_inference_ms=context.get("model_inference_ms"),
            )
    
    @contextmanager
    def measure_model_inference(self, model_name: str) -> Generator[None, None, None]:
        """Context manager to measure model inference time.
        
        Args:
            model_name: Name of the ML model
        """
        start_time = time.perf_counter()
        
        try:
            yield
        finally:
            duration_ms = (time.perf_counter() - start_time) * 1000
            self.record_model_inference(model_name, duration_ms)
    
    def add_handler(self, handler: Callable[[MetricValue], None]) -> None:
        """Add a metric handler for external emission.
        
        Args:
            handler: Callable that receives MetricValue objects
        """
        self._handlers.append(handler)
    
    def _emit(self, metric: MetricValue) -> None:
        """Emit metric to all registered handlers."""
        for handler in self._handlers:
            try:
                handler(metric)
            except Exception as e:
                logger.warning(f"Metric handler error: {e}")
    
    def get_latency_stats(self, endpoint: Optional[str] = None) -> Dict[str, Any]:
        """Get latency statistics.
        
        Args:
            endpoint: Optional endpoint to filter by
            
        Returns:
            Dictionary with latency statistics
        """
        with self._metrics_lock:
            metrics = self._latency_metrics
            if endpoint:
                metrics = [m for m in metrics if m.endpoint == endpoint]
            
            if not metrics:
                return {"count": 0}
            
            durations = [m.duration_ms for m in metrics]
            return {
                "count": len(durations),
                "min_ms": min(durations),
                "max_ms": max(durations),
                "avg_ms": sum(durations) / len(durations),
                "p50_ms": sorted(durations)[len(durations) // 2],
                "p95_ms": sorted(durations)[int(len(durations) * 0.95)] if len(durations) >= 20 else max(durations),
            }
    
    def get_request_counts(self) -> Dict[str, Dict[int, int]]:
        """Get request counts by endpoint and status code."""
        with self._metrics_lock:
            return dict(self._request_counts)
    
    def get_model_inference_stats(self) -> Dict[str, Dict[str, float]]:
        """Get model inference time statistics."""
        with self._metrics_lock:
            stats = {}
            for model, times in self._model_inference_times.items():
                if times:
                    stats[model] = {
                        "count": len(times),
                        "min_ms": min(times),
                        "max_ms": max(times),
                        "avg_ms": sum(times) / len(times),
                    }
            return stats
    
    def clear(self) -> None:
        """Clear all collected metrics."""
        with self._metrics_lock:
            self._latency_metrics.clear()
            self._memory_metrics.clear()
            self._request_counts.clear()
            self._model_inference_times.clear()
            self._custom_metrics.clear()


def get_metrics_emitter() -> MetricsEmitter:
    """Get the metrics emitter singleton."""
    return MetricsEmitter()
