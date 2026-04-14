"""Metrics infrastructure module.

Provides metrics emission for observability.

Requirements: 7.1-7.4, 10.5 - Metrics for latency, memory, requests.
"""

from kyc_api.infrastructure.metrics.metrics_emitter import (
    LatencyMetric,
    MemoryMetric,
    MetricsEmitter,
    MetricValue,
    get_metrics_emitter,
)

__all__ = [
    "LatencyMetric",
    "MemoryMetric",
    "MetricsEmitter",
    "MetricValue",
    "get_metrics_emitter",
]
