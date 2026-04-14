"""Correlation and distributed tracing support.

Requirements: 6.7, 7.5, 7.6 - Correlation across threads and distributed tracing.
"""

from __future__ import annotations

import uuid
from contextvars import Token, copy_context
from dataclasses import dataclass
from typing import Any, Callable, Optional, TypeVar

from kyc_api.infrastructure.logging.structured_logger import (
    client_id_var,
    correlation_id_var,
    request_id_var,
    span_id_var,
    trace_id_var,
)

T = TypeVar("T")


@dataclass
class TraceContext:
    """Context for distributed tracing.
    
    Requirements: 7.5, 7.6 - Distributed tracing support.
    """
    
    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None
    
    @classmethod
    def create_root(cls) -> "TraceContext":
        """Create a new root trace context."""
        return cls(
            trace_id=str(uuid.uuid4()),
            span_id=str(uuid.uuid4())[:16],
            parent_span_id=None,
        )
    
    def create_child(self) -> "TraceContext":
        """Create a child span context."""
        return TraceContext(
            trace_id=self.trace_id,
            span_id=str(uuid.uuid4())[:16],
            parent_span_id=self.span_id,
        )
    
    def to_headers(self) -> dict[str, str]:
        """Convert to HTTP headers for propagation."""
        headers = {
            DistributedTracer.TRACE_HEADER: self.trace_id,
            DistributedTracer.SPAN_HEADER: self.span_id,
        }
        if self.parent_span_id:
            headers[DistributedTracer.PARENT_SPAN_HEADER] = self.parent_span_id
        return headers


class DistributedTracer:
    """Distributed tracing support for cross-component correlation.
    
    Requirements: 7.5, 7.6 - Distributed tracing with trace-id and span-id.
    """
    
    TRACE_HEADER = "X-Trace-ID"
    SPAN_HEADER = "X-Span-ID"
    PARENT_SPAN_HEADER = "X-Parent-Span-ID"
    REQUEST_ID_HEADER = "X-Request-ID"
    CORRELATION_ID_HEADER = "X-Correlation-ID"
    CLIENT_ID_HEADER = "X-Client-ID"
    
    @staticmethod
    def extract_from_headers(headers: dict[str, str]) -> Optional[TraceContext]:
        """Extract trace context from HTTP headers.
        
        Args:
            headers: HTTP headers dictionary
            
        Returns:
            TraceContext if trace headers present, None otherwise
        """
        # Case-insensitive header lookup
        headers_lower = {k.lower(): v for k, v in headers.items()}
        
        trace_id = headers_lower.get(DistributedTracer.TRACE_HEADER.lower())
        if not trace_id:
            return None
        
        return TraceContext(
            trace_id=trace_id,
            span_id=headers_lower.get(
                DistributedTracer.SPAN_HEADER.lower(),
                str(uuid.uuid4())[:16],
            ),
            parent_span_id=headers_lower.get(DistributedTracer.PARENT_SPAN_HEADER.lower()),
        )
    
    @staticmethod
    def inject_to_headers(headers: dict[str, str], context: TraceContext) -> dict[str, str]:
        """Inject trace context into HTTP headers.
        
        Args:
            headers: Existing headers dictionary
            context: Trace context to inject
            
        Returns:
            Headers with trace context added
        """
        headers.update(context.to_headers())
        return headers


class RequestContext:
    """Manager for request-scoped context variables.
    
    Requirements: 6.1, 6.2, 6.3, 6.7 - Request context management.
    """
    
    def __init__(
        self,
        request_id: Optional[str] = None,
        client_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        trace_context: Optional[TraceContext] = None,
    ):
        """Initialize request context.
        
        Args:
            request_id: Unique request identifier (generated if not provided)
            client_id: Client identifier from headers
            correlation_id: Correlation ID for request chain (generated if not provided)
            trace_context: Distributed trace context
        """
        self.request_id = request_id or str(uuid.uuid4())
        self.client_id = client_id or ""
        self.correlation_id = correlation_id or str(uuid.uuid4())
        self.trace_context = trace_context or TraceContext.create_root()
        
        self._tokens: list[Token[str]] = []
    
    @classmethod
    def from_headers(cls, headers: dict[str, str]) -> "RequestContext":
        """Create request context from HTTP headers.
        
        Args:
            headers: HTTP headers dictionary
            
        Returns:
            RequestContext populated from headers
        """
        # Case-insensitive header lookup
        headers_lower = {k.lower(): v for k, v in headers.items()}
        
        return cls(
            request_id=headers_lower.get(
                DistributedTracer.REQUEST_ID_HEADER.lower()
            ),
            client_id=headers_lower.get(
                DistributedTracer.CLIENT_ID_HEADER.lower()
            ),
            correlation_id=headers_lower.get(
                DistributedTracer.CORRELATION_ID_HEADER.lower()
            ),
            trace_context=DistributedTracer.extract_from_headers(headers),
        )
    
    def __enter__(self) -> "RequestContext":
        """Enter context manager, setting context variables."""
        self._tokens = [
            request_id_var.set(self.request_id),
            client_id_var.set(self.client_id),
            correlation_id_var.set(self.correlation_id),
            trace_id_var.set(self.trace_context.trace_id),
            span_id_var.set(self.trace_context.span_id),
        ]
        return self
    
    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit context manager, resetting context variables."""
        for token in self._tokens:
            # Reset each context variable to its previous value
            if hasattr(token, "var"):
                token.var.reset(token)
    
    def to_headers(self) -> dict[str, str]:
        """Convert context to HTTP headers for propagation."""
        headers = {
            DistributedTracer.REQUEST_ID_HEADER: self.request_id,
            DistributedTracer.CORRELATION_ID_HEADER: self.correlation_id,
        }
        if self.client_id:
            headers[DistributedTracer.CLIENT_ID_HEADER] = self.client_id
        headers.update(self.trace_context.to_headers())
        return headers


def get_current_request_id() -> str:
    """Get the current request ID from context."""
    return request_id_var.get()


def get_current_correlation_id() -> str:
    """Get the current correlation ID from context."""
    return correlation_id_var.get()


def get_current_client_id() -> str:
    """Get the current client ID from context."""
    return client_id_var.get()


def get_current_trace_context() -> Optional[TraceContext]:
    """Get the current trace context from context variables."""
    trace_id = trace_id_var.get()
    if not trace_id:
        return None
    return TraceContext(
        trace_id=trace_id,
        span_id=span_id_var.get(),
    )


def run_with_context(func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
    """Run a function with the current context copied.
    
    Useful for running functions in thread pools while preserving context.
    
    Args:
        func: Function to run
        *args: Positional arguments
        **kwargs: Keyword arguments
        
    Returns:
        Function result
    """
    ctx = copy_context()
    return ctx.run(func, *args, **kwargs)
