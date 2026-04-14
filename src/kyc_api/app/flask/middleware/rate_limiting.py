"""Rate limiting middleware for Flask.

Implements token bucket rate limiting for API protection.

Requirements: 14.6 - Rate limiting for resource protection.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from flask import Flask, Response, g, jsonify, request

from kyc_api.infrastructure.errors import ClientError, ErrorCode
from kyc_api.infrastructure.logging.structured_logger import get_logger

logger = get_logger(__name__)


class RateLimitExceeded(ClientError):
    """Rate limit exceeded error."""
    
    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: Optional[int] = None,
    ):
        details = {}
        if retry_after:
            details["retry_after_seconds"] = retry_after
        
        super().__init__(
            code=ErrorCode.RATE_LIMITED,
            message=message,
            details=details if details else None,
        )
        self.retry_after = retry_after


@dataclass
class TokenBucket:
    """Token bucket for rate limiting.
    
    Implements the token bucket algorithm where tokens are added
    at a fixed rate and consumed by requests.
    """
    
    capacity: float  # Maximum tokens
    refill_rate: float  # Tokens per second
    tokens: float = field(default=0.0)
    last_refill: float = field(default_factory=time.monotonic)
    lock: threading.Lock = field(default_factory=threading.Lock)
    
    def __post_init__(self) -> None:
        """Initialize with full bucket."""
        self.tokens = self.capacity
    
    def _refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(
            self.capacity,
            self.tokens + elapsed * self.refill_rate
        )
        self.last_refill = now
    
    def consume(self, tokens: float = 1.0) -> bool:
        """Try to consume tokens from the bucket.
        
        Args:
            tokens: Number of tokens to consume
            
        Returns:
            True if tokens were consumed, False if insufficient
        """
        with self.lock:
            self._refill()
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False
    
    def time_until_available(self, tokens: float = 1.0) -> float:
        """Calculate time until tokens will be available.
        
        Args:
            tokens: Number of tokens needed
            
        Returns:
            Seconds until tokens available (0 if available now)
        """
        with self.lock:
            self._refill()
            if self.tokens >= tokens:
                return 0.0
            needed = tokens - self.tokens
            return needed / self.refill_rate


@dataclass
class SlidingWindowCounter:
    """Sliding window counter for rate limiting.
    
    Provides smoother rate limiting than fixed windows by
    interpolating between current and previous window counts.
    """
    
    window_size: float  # Window size in seconds
    max_requests: int  # Maximum requests per window
    current_count: int = 0
    previous_count: int = 0
    window_start: float = field(default_factory=time.monotonic)
    lock: threading.Lock = field(default_factory=threading.Lock)
    
    def _get_window_position(self) -> tuple[float, bool]:
        """Get position in current window and check if new window.
        
        Returns:
            Tuple of (position_in_window, is_new_window)
        """
        now = time.monotonic()
        elapsed = now - self.window_start
        
        if elapsed >= self.window_size:
            # Move to new window
            windows_passed = int(elapsed / self.window_size)
            if windows_passed == 1:
                self.previous_count = self.current_count
            else:
                self.previous_count = 0
            self.current_count = 0
            self.window_start = now - (elapsed % self.window_size)
            elapsed = elapsed % self.window_size
            return elapsed / self.window_size, True
        
        return elapsed / self.window_size, False
    
    def check_and_increment(self) -> tuple[bool, float]:
        """Check if request is allowed and increment counter.
        
        Returns:
            Tuple of (is_allowed, estimated_count)
        """
        with self.lock:
            position, _ = self._get_window_position()
            
            # Weighted count: previous * (1 - position) + current
            estimated = (
                self.previous_count * (1 - position) +
                self.current_count
            )
            
            if estimated >= self.max_requests:
                return False, estimated
            
            self.current_count += 1
            return True, estimated + 1
    
    def time_until_available(self) -> float:
        """Estimate time until a request will be allowed.
        
        Returns:
            Seconds until request likely allowed
        """
        with self.lock:
            position, _ = self._get_window_position()
            
            # If we're rate limited, estimate when we'll have capacity
            estimated = (
                self.previous_count * (1 - position) +
                self.current_count
            )
            
            if estimated < self.max_requests:
                return 0.0
            
            # Estimate based on window progression
            return self.window_size * (1 - position)


class RateLimiter:
    """Rate limiter with per-client tracking.
    
    Requirement 14.6: Implement rate limiting for resource protection.
    """
    
    def __init__(
        self,
        requests_per_minute: int = 60,
        burst_size: Optional[int] = None,
        algorithm: str = "token_bucket",
    ):
        """Initialize rate limiter.
        
        Args:
            requests_per_minute: Maximum requests per minute
            burst_size: Maximum burst size (defaults to requests_per_minute)
            algorithm: "token_bucket" or "sliding_window"
        """
        self.requests_per_minute = requests_per_minute
        self.burst_size = burst_size or requests_per_minute
        self.algorithm = algorithm
        self._buckets: dict[str, TokenBucket | SlidingWindowCounter] = {}
        self._lock = threading.Lock()
    
    def _get_bucket(
        self,
        key: str,
    ) -> TokenBucket | SlidingWindowCounter:
        """Get or create bucket for key.
        
        Args:
            key: Client identifier
            
        Returns:
            Rate limiting bucket
        """
        with self._lock:
            if key not in self._buckets:
                if self.algorithm == "sliding_window":
                    self._buckets[key] = SlidingWindowCounter(
                        window_size=60.0,
                        max_requests=self.requests_per_minute,
                    )
                else:
                    self._buckets[key] = TokenBucket(
                        capacity=float(self.burst_size),
                        refill_rate=self.requests_per_minute / 60.0,
                    )
            return self._buckets[key]
    
    def is_allowed(self, key: str) -> tuple[bool, Optional[int]]:
        """Check if request is allowed for key.
        
        Args:
            key: Client identifier
            
        Returns:
            Tuple of (is_allowed, retry_after_seconds)
        """
        bucket = self._get_bucket(key)
        
        if isinstance(bucket, TokenBucket):
            if bucket.consume():
                return True, None
            retry_after = int(bucket.time_until_available()) + 1
            return False, retry_after
        else:
            allowed, _ = bucket.check_and_increment()
            if allowed:
                return True, None
            retry_after = int(bucket.time_until_available()) + 1
            return False, retry_after
    
    def cleanup_old_buckets(self, max_age_seconds: float = 3600) -> int:
        """Remove buckets that haven't been used recently.
        
        Args:
            max_age_seconds: Maximum age before cleanup
            
        Returns:
            Number of buckets removed
        """
        now = time.monotonic()
        removed = 0
        
        with self._lock:
            keys_to_remove = []
            for key, bucket in self._buckets.items():
                if isinstance(bucket, TokenBucket):
                    if now - bucket.last_refill > max_age_seconds:
                        keys_to_remove.append(key)
                else:
                    if now - bucket.window_start > max_age_seconds:
                        keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self._buckets[key]
                removed += 1
        
        if removed > 0:
            logger.debug(f"Cleaned up {removed} rate limit buckets")
        
        return removed


class RateLimitingMiddleware:
    """Flask middleware for rate limiting.
    
    Requirement 14.6: Rate limiting for resource protection.
    """
    
    def __init__(
        self,
        app: Optional[Flask] = None,
        requests_per_minute: int = 60,
        burst_size: Optional[int] = None,
        key_func: Optional[Callable[[], str]] = None,
        exempt_paths: Optional[list[str]] = None,
    ):
        """Initialize middleware.
        
        Args:
            app: Flask application instance
            requests_per_minute: Maximum requests per minute
            burst_size: Maximum burst size
            key_func: Function to extract client key (defaults to IP)
            exempt_paths: Paths exempt from rate limiting
        """
        self.limiter = RateLimiter(
            requests_per_minute=requests_per_minute,
            burst_size=burst_size,
        )
        self.key_func = key_func or self._default_key_func
        self.exempt_paths = set(exempt_paths or ["/health", "/ready"])
        
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app: Flask) -> None:
        """Initialize middleware with Flask app.
        
        Args:
            app: Flask application instance
        """
        app.before_request(self._check_rate_limit)
        app.after_request(self._add_rate_limit_headers)
        
        # Register error handler
        @app.errorhandler(RateLimitExceeded)
        def handle_rate_limit(error: RateLimitExceeded) -> tuple[Response, int]:
            response = jsonify(error.to_response())
            if error.retry_after:
                response.headers["Retry-After"] = str(error.retry_after)
            return response, error.http_status
    
    @staticmethod
    def _default_key_func() -> str:
        """Default key function using client IP and client-id header."""
        client_id = request.headers.get("X-Client-ID", "")
        if client_id:
            return f"client:{client_id}"
        return f"ip:{request.remote_addr}"
    
    def _check_rate_limit(self) -> Optional[Response]:
        """Check rate limit before processing request."""
        # Skip exempt paths
        if request.path in self.exempt_paths:
            return None
        
        key = self.key_func()
        allowed, retry_after = self.limiter.is_allowed(key)
        
        if not allowed:
            logger.warning(
                "Rate limit exceeded",
                extra={
                    "extra": {
                        "client_key": key,
                        "path": request.path,
                        "retry_after": retry_after,
                    }
                }
            )
            raise RateLimitExceeded(
                message="Too many requests. Please try again later.",
                retry_after=retry_after,
            )
        
        # Store for headers
        g.rate_limit_key = key
        return None
    
    def _add_rate_limit_headers(self, response: Response) -> Response:
        """Add rate limit headers to response."""
        # Add standard rate limit headers
        response.headers["X-RateLimit-Limit"] = str(
            self.limiter.requests_per_minute
        )
        
        return response
