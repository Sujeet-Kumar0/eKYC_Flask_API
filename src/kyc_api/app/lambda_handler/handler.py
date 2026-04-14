"""AWS Lambda handler for KYC-API.

This module provides the Lambda entry point using Mangum to adapt
the Flask application for AWS Lambda + API Gateway.

The handler is optimized for Lambda container reuse:
- Application is initialized once per container lifecycle
- Models are loaded at cold start and reused across invocations
- Startup metrics are logged for monitoring cold start performance
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

import psutil
from mangum import Mangum

if TYPE_CHECKING:
    from aws_lambda_powertools.utilities.typing import LambdaContext

# Global state for container reuse
_app = None
_handler: Mangum | None = None
_is_cold_start = True
_startup_metrics: dict[str, Any] = {}


class LambdaStartupTracker:
    """Track and log Lambda cold start metrics."""

    def __init__(self) -> None:
        """Initialize the startup tracker."""
        self._start_time = time.perf_counter()
        self._memory_before = self._get_memory_mb()
        self._model_load_times: dict[str, float] = {}

    def _get_memory_mb(self) -> float:
        """Get current memory usage in MB."""
        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024

    def record_model_load(self, model_name: str, duration_ms: float) -> None:
        """Record individual model load time."""
        self._model_load_times[model_name] = duration_ms

    def finalize(self) -> dict[str, Any]:
        """Finalize and return startup metrics."""
        total_time_ms = (time.perf_counter() - self._start_time) * 1000
        memory_after = self._get_memory_mb()

        metrics = {
            "startup_time_ms": total_time_ms,
            "memory_before_mb": self._memory_before,
            "memory_after_mb": memory_after,
            "memory_delta_mb": memory_after - self._memory_before,
            "model_load_times": self._model_load_times,
        }

        return metrics


def _initialize_app() -> Mangum:
    """Initialize the Flask application and Mangum handler.

    This is called once per Lambda container lifecycle (cold start).
    """
    global _startup_metrics

    from kyc_api.app.flask.app import create_app
    from kyc_api.infrastructure.logging import get_logger

    logger = get_logger(__name__)

    # Track startup metrics
    tracker = LambdaStartupTracker()

    logger.info("Lambda cold start: initializing application")

    # Create Flask app
    app = create_app()

    # Finalize startup metrics
    _startup_metrics = tracker.finalize()

    logger.info(
        "Lambda cold start completed",
        extra={"startup_metrics": _startup_metrics},
    )

    # Create Mangum handler
    # lifespan="off" because Flask doesn't use ASGI lifespan
    return Mangum(app, lifespan="off")


def get_handler() -> Mangum:
    """Get or create the Mangum handler.

    Uses lazy initialization for Lambda container reuse.
    """
    global _handler, _is_cold_start

    if _handler is None:
        _handler = _initialize_app()
        _is_cold_start = False

    return _handler


def lambda_handler(event: dict[str, Any], context: "LambdaContext") -> dict[str, Any]:
    """AWS Lambda entry point.

    This function is invoked by AWS Lambda for each request.
    The handler is reused across warm invocations for performance.

    Args:
        event: API Gateway event containing the HTTP request
        context: Lambda context with runtime information

    Returns:
        API Gateway response dictionary
    """
    from kyc_api.infrastructure.logging import get_logger

    logger = get_logger(__name__)

    # Log request info
    logger.info(
        "Lambda invocation",
        extra={
            "is_cold_start": _is_cold_start,
            "request_id": context.aws_request_id,
            "function_name": context.function_name,
            "memory_limit_mb": context.memory_limit_in_mb,
            "remaining_time_ms": context.get_remaining_time_in_millis(),
        },
    )

    # Get or create handler
    handler = get_handler()

    # Process request
    response = handler(event, context)

    return response


# Export for AWS Lambda
handler = lambda_handler
