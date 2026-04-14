"""Memory tracking middleware for Flask requests.

Requirement 18.6: Track and log memory usage per request for monitoring.
"""

from __future__ import annotations

import gc
import logging
from functools import wraps
from typing import Any, Callable

from flask import Flask, g, request

from kyc_api.infrastructure.memory import (
    MemoryTracker,
    cleanup_cuda_cache,
    force_garbage_collection,
)

logger = logging.getLogger(__name__)


def init_memory_tracking(app: Flask) -> None:
    """Initialize memory tracking middleware for Flask app.
    
    Tracks memory usage before and after each request, logging deltas
    for monitoring and debugging memory issues.
    
    Args:
        app: Flask application instance
    """
    tracker = MemoryTracker()
    
    @app.before_request
    def track_memory_before() -> None:
        """Take memory snapshot before request processing."""
        g.memory_before = tracker.take_snapshot()
    
    @app.after_request
    def track_memory_after(response: Any) -> Any:
        """Log memory delta after request processing."""
        if not hasattr(g, "memory_before"):
            return response
        
        # Force garbage collection before measuring
        gc.collect()
        
        after = tracker.take_snapshot()
        delta = tracker.measure_delta(g.memory_before, after)
        
        # Build log context
        log_extra = {
            "memory_delta": delta.to_dict(),
            "extra": delta.to_dict(),
            "endpoint": request.endpoint,
            "method": request.method,
            "path": request.path,
            "status_code": response.status_code,
        }
        
        # Get request ID if available
        if hasattr(g, "request_id"):
            log_extra["request_id"] = g.request_id
        
        # Log based on delta magnitude
        if abs(delta.rss_delta_mb) >= 50.0:
            logger.warning("request_memory_very_high", extra=log_extra)
        elif abs(delta.rss_delta_mb) >= 10.0:
            logger.info("request_memory_elevated", extra=log_extra)
        else:
            logger.debug("request_memory_normal", extra=log_extra)
        
        return response
    
    @app.teardown_request
    def cleanup_request_resources(exception: Any = None) -> None:
        """Clean up resources after request completes.
        
        Requirement 18.1: Perform garbage collection on request-scoped resources.
        Requirement 18.5: Call torch.cuda.empty_cache() after inference.
        """
        # Clear CUDA cache if any GPU operations occurred
        cleanup_cuda_cache()
        
        # Force garbage collection
        force_garbage_collection()


def track_memory(operation: str) -> Callable:
    """Decorator to track memory usage for specific operations.
    
    Args:
        operation: Name of the operation for logging
        
    Returns:
        Decorated function with memory tracking
        
    Example:
        @track_memory("aadhaar_ocr")
        def extract_aadhaar(image):
            # Memory tracked automatically
            return process(image)
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            tracker = MemoryTracker()
            before = tracker.take_snapshot()
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                gc.collect()
                after = tracker.take_snapshot()
                delta = tracker.measure_delta(before, after)
                
                log_extra = {
                    "operation": operation,
                    "function": func.__name__,
                    "memory_delta": delta.to_dict(),
                }
                
                if hasattr(g, "request_id"):
                    log_extra["request_id"] = g.request_id
                
                logger.debug("operation_memory_tracked", extra=log_extra)
        
        return wrapper
    return decorator
