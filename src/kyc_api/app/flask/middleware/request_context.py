"""Request context middleware for Flask.

Generates and propagates request-id, correlation-id, and extracts client-id.

Requirements: 6.1, 6.2, 6.3, 6.7 - Request context management.
"""

from __future__ import annotations

import time
import uuid
from functools import wraps
from typing import Any, Callable, Optional

from flask import Flask, Response, g, request

from kyc_api.infrastructure.logging.correlation import (
    DistributedTracer,
    RequestContext,
    TraceContext,
)
from kyc_api.infrastructure.logging.structured_logger import (
    client_id_var,
    correlation_id_var,
    get_logger,
    request_id_var,
    span_id_var,
    trace_id_var,
)

logger = get_logger(__name__)


class RequestContextMiddleware:
    """Middleware to manage request context for logging and tracing.
    
    Requirements:
    - 6.1: Generate unique request-id for each request
    - 6.2: Extract/generate correlation-id for request chains
    - 6.3: Extract client-id from headers
    - 6.7: Propagate context across threads
    """
    
    REQUEST_ID_HEADER = "X-Request-ID"
    CORRELATION_ID_HEADER = "X-Correlation-ID"
    CLIENT_ID_HEADER = "X-Client-ID"
    
    def __init__(self, app: Optional[Flask] = None):
        """Initialize middleware.
        
        Args:
            app: Flask application instance
        """
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app: Flask) -> None:
        """Initialize middleware with Flask app.
        
        Args:
            app: Flask application instance
        """
        app.before_request(self._before_request)
        app.after_request(self._after_request)
        app.teardown_request(self._teardown_request)
    
    def _before_request(self) -> None:
        """Set up request context before handling request."""
        # Record start time for latency tracking
        g.request_start_time = time.perf_counter()
        
        # Extract or generate request ID
        request_id = request.headers.get(
            self.REQUEST_ID_HEADER,
            str(uuid.uuid4())
        )
        
        # Extract or generate correlation ID
        correlation_id = request.headers.get(
            self.CORRELATION_ID_HEADER,
            str(uuid.uuid4())
        )
        
        # Extract client ID (optional)
        client_id = request.headers.get(self.CLIENT_ID_HEADER, "")
        
        # Extract or create trace context
        trace_context = DistributedTracer.extract_from_headers(
            dict(request.headers)
        )
        if trace_context is None:
            trace_context = TraceContext.create_root()
        
        # Store in Flask's g object for access during request
        g.request_id = request_id
        g.correlation_id = correlation_id
        g.client_id = client_id
        g.trace_context = trace_context
        
        # Set context variables for logging
        request_id_var.set(request_id)
        correlation_id_var.set(correlation_id)
        client_id_var.set(client_id)
        trace_id_var.set(trace_context.trace_id)
        span_id_var.set(trace_context.span_id)
        
        # Log request start
        logger.info(
            "Request started",
            extra={
                "extra": {
                    "method": request.method,
                    "path": request.path,
                    "remote_addr": request.remote_addr,
                    "content_length": request.content_length,
                }
            }
        )
    
    def _after_request(self, response: Response) -> Response:
        """Add context headers to response.
        
        Args:
            response: Flask response object
            
        Returns:
            Response with added headers
        """
        # Add request context headers to response
        if hasattr(g, "request_id"):
            response.headers[self.REQUEST_ID_HEADER] = g.request_id
        if hasattr(g, "correlation_id"):
            response.headers[self.CORRELATION_ID_HEADER] = g.correlation_id
        
        # Add trace headers
        if hasattr(g, "trace_context"):
            response.headers[DistributedTracer.TRACE_HEADER] = g.trace_context.trace_id
            response.headers[DistributedTracer.SPAN_HEADER] = g.trace_context.span_id
        
        # Calculate and log request duration
        if hasattr(g, "request_start_time"):
            duration_ms = (time.perf_counter() - g.request_start_time) * 1000
            logger.info(
                "Request completed",
                extra={
                    "extra": {
                        "method": request.method,
                        "path": request.path,
                        "status_code": response.status_code,
                        "duration_ms": round(duration_ms, 2),
                        "content_length": response.content_length,
                    }
                }
            )
        
        return response
    
    def _teardown_request(self, exception: Optional[Exception] = None) -> None:
        """Clean up request context.
        
        Args:
            exception: Exception if request failed
        """
        # Reset context variables
        request_id_var.set("")
        correlation_id_var.set("")
        client_id_var.set("")
        trace_id_var.set("")
        span_id_var.set("")
        
        # Log exception if present
        if exception is not None:
            logger.error(
                "Request failed with exception",
                extra={"extra": {"error": str(exception)}},
                exc_info=True
            )


def get_request_id() -> str:
    """Get current request ID from Flask context.
    
    Returns:
        Request ID or empty string if not in request context
    """
    return getattr(g, "request_id", "") or request_id_var.get()


def get_correlation_id() -> str:
    """Get current correlation ID from Flask context.
    
    Returns:
        Correlation ID or empty string if not in request context
    """
    return getattr(g, "correlation_id", "") or correlation_id_var.get()


def get_client_id() -> str:
    """Get current client ID from Flask context.
    
    Returns:
        Client ID or empty string if not in request context
    """
    return getattr(g, "client_id", "") or client_id_var.get()


def with_request_context(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to propagate request context to background tasks.
    
    Use this when spawning background threads/tasks that need
    access to the current request context.
    
    Args:
        func: Function to wrap
        
    Returns:
        Wrapped function that preserves request context
    """
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        # Capture current context
        req_id = get_request_id()
        corr_id = get_correlation_id()
        cli_id = get_client_id()
        trace_id = trace_id_var.get()
        span_id = span_id_var.get()
        
        # Create context manager for the background task
        ctx = RequestContext(
            request_id=req_id,
            client_id=cli_id,
            correlation_id=corr_id,
            trace_context=TraceContext(
                trace_id=trace_id or str(uuid.uuid4()),
                span_id=span_id or str(uuid.uuid4())[:16],
            ) if trace_id else None,
        )
        
        with ctx:
            return func(*args, **kwargs)
    
    return wrapper
