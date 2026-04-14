"""Flask middleware for cross-cutting concerns.

Provides middleware for:
- Request context management (request-id, correlation-id, client-id)
- Schema validation for incoming requests
- Centralized error handling
- Rate limiting
- Memory tracking

Requirements: 6.1-6.7, 8.2-8.5, 9.1, 9.3, 14.6, 18.1-18.6
"""

from kyc_api.app.flask.middleware.error_handling import (
    ErrorHandlingMiddleware,
    create_error_response,
)
from kyc_api.app.flask.middleware.memory_tracking import (
    init_memory_tracking,
    track_memory,
)
from kyc_api.app.flask.middleware.rate_limiting import (
    RateLimitExceeded,
    RateLimiter,
    RateLimitingMiddleware,
    SlidingWindowCounter,
    TokenBucket,
)
from kyc_api.app.flask.middleware.request_context import (
    RequestContextMiddleware,
    get_client_id,
    get_correlation_id,
    get_request_id,
    with_request_context,
)
from kyc_api.app.flask.middleware.schema_validation import (
    SchemaValidationMiddleware,
    SchemaValidator,
    ValidationError,
    get_validator,
    validate_image_request,
    validate_json_request,
)

__all__ = [
    # Request context
    "RequestContextMiddleware",
    "get_request_id",
    "get_correlation_id",
    "get_client_id",
    "with_request_context",
    # Schema validation
    "SchemaValidationMiddleware",
    "SchemaValidator",
    "ValidationError",
    "get_validator",
    "validate_json_request",
    "validate_image_request",
    # Error handling
    "ErrorHandlingMiddleware",
    "create_error_response",
    # Rate limiting
    "RateLimitingMiddleware",
    "RateLimiter",
    "RateLimitExceeded",
    "TokenBucket",
    "SlidingWindowCounter",
    # Memory tracking
    "init_memory_tracking",
    "track_memory",
]
