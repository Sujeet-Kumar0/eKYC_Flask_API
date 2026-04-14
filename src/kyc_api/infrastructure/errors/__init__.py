"""Error handling infrastructure.

Provides unified error taxonomy, base exception classes, and centralized
error handling with fault isolation.

Requirements: 8.1-8.6 - Unified error handling strategy.
"""

from __future__ import annotations

import logging
import traceback
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from kyc_api.infrastructure.logging import get_current_request_id


class ErrorCategory(Enum):
    """Error category for classification.
    
    Requirement: 8.6 - Categorize errors as client, server, or transient.
    """
    
    CLIENT_ERROR = "client_error"  # 4xx - Client's fault
    SERVER_ERROR = "server_error"  # 5xx - Server's fault
    TRANSIENT_ERROR = "transient_error"  # Retryable errors


class ErrorCode(Enum):
    """Error codes for all application errors.
    
    Requirement: 8.1 - Clear error taxonomy with ErrorCode enum.
    """
    
    # Client errors (E0xx)
    INVALID_IMAGE = "E001"
    INVALID_IMAGE_FORMAT = "E002"
    INVALID_IMAGE_SIZE = "E003"
    INVALID_DOCUMENT_TYPE = "E004"
    VALIDATION_FAILED = "E005"
    MISSING_REQUIRED_FIELD = "E006"
    INVALID_REQUEST_FORMAT = "E007"
    UNSUPPORTED_OPERATION = "E008"
    
    # Authentication/Authorization errors (E0xx)
    UNAUTHORIZED = "E010"
    FORBIDDEN = "E011"
    RATE_LIMITED = "E012"
    
    # Server errors (E1xx)
    MODEL_INFERENCE_FAILED = "E100"
    MODEL_NOT_LOADED = "E101"
    OCR_SERVICE_FAILED = "E102"
    FACE_MATCHING_FAILED = "E103"
    ADDRESS_LOOKUP_FAILED = "E104"
    SEGMENTATION_FAILED = "E105"
    CLASSIFICATION_FAILED = "E106"
    INTERNAL_ERROR = "E199"
    
    # Transient errors (E2xx)
    EXTERNAL_SERVICE_TIMEOUT = "E200"
    EXTERNAL_SERVICE_UNAVAILABLE = "E201"
    RESOURCE_EXHAUSTED = "E202"
    TEMPORARY_FAILURE = "E203"
    
    # Configuration errors (E3xx)
    CONFIGURATION_ERROR = "E300"
    MISSING_CONFIGURATION = "E301"
    INVALID_CONFIGURATION = "E302"
    
    # Unknown error
    UNKNOWN_ERROR = "E999"


# HTTP status code mapping
ERROR_HTTP_STATUS: dict[ErrorCategory, int] = {
    ErrorCategory.CLIENT_ERROR: 400,
    ErrorCategory.SERVER_ERROR: 500,
    ErrorCategory.TRANSIENT_ERROR: 503,
}

# Specific error code to HTTP status overrides
ERROR_CODE_HTTP_STATUS: dict[ErrorCode, int] = {
    ErrorCode.UNAUTHORIZED: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.INVALID_IMAGE_SIZE: 413,
    ErrorCode.EXTERNAL_SERVICE_TIMEOUT: 504,
    ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE: 503,
}


@dataclass
class AppError(Exception):
    """Base application error with taxonomy.
    
    Requirements: 8.1, 8.3, 8.4, 8.5 - Base error with sanitization.
    """
    
    code: ErrorCode
    category: ErrorCategory
    message: str  # Client-safe message
    internal_message: Optional[str] = None  # Internal details for logging
    details: Optional[dict[str, Any]] = None  # Additional context
    cause: Optional[Exception] = None  # Original exception
    
    def __post_init__(self) -> None:
        """Initialize exception with message."""
        super().__init__(self.message)
    
    @property
    def http_status(self) -> int:
        """Get HTTP status code for this error."""
        # Check for specific error code override
        if self.code in ERROR_CODE_HTTP_STATUS:
            return ERROR_CODE_HTTP_STATUS[self.code]
        # Fall back to category-based status
        return ERROR_HTTP_STATUS.get(self.category, 500)
    
    @property
    def is_retryable(self) -> bool:
        """Check if this error is retryable."""
        return self.category == ErrorCategory.TRANSIENT_ERROR
    
    def to_response(self) -> dict[str, Any]:
        """Convert to client-safe response.
        
        Requirement: 8.3 - Not expose internal details to clients.
        """
        response = {
            "status": -1,
            "errorCode": self.code.value,
            "message": self.message,
        }
        
        # Include request ID for correlation
        if request_id := get_current_request_id():
            response["requestId"] = request_id
        
        # Include safe details if provided
        if self.details:
            # Filter out any potentially sensitive keys
            safe_details = {
                k: v for k, v in self.details.items()
                if not any(s in k.lower() for s in ["password", "secret", "key", "token"])
            }
            if safe_details:
                response["details"] = safe_details
        
        return response
    
    def to_log_context(self) -> dict[str, Any]:
        """Get full context for internal logging.
        
        Requirement: 8.4 - Log full error context internally.
        """
        context = {
            "error_code": self.code.value,
            "error_category": self.category.value,
            "message": self.message,
            "http_status": self.http_status,
        }
        
        if self.internal_message:
            context["internal_message"] = self.internal_message
        
        if self.details:
            context["details"] = self.details
        
        if self.cause:
            context["cause_type"] = type(self.cause).__name__
            context["cause_message"] = str(self.cause)
        
        return context


# Specific error classes for common scenarios

class ClientError(AppError):
    """Base class for client errors (4xx)."""
    
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        internal_message: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        super().__init__(
            code=code,
            category=ErrorCategory.CLIENT_ERROR,
            message=message,
            internal_message=internal_message,
            details=details,
            cause=cause,
        )


class ServerError(AppError):
    """Base class for server errors (5xx)."""
    
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        internal_message: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        super().__init__(
            code=code,
            category=ErrorCategory.SERVER_ERROR,
            message=message,
            internal_message=internal_message,
            details=details,
            cause=cause,
        )


class TransientError(AppError):
    """Base class for transient/retryable errors."""
    
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        internal_message: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        super().__init__(
            code=code,
            category=ErrorCategory.TRANSIENT_ERROR,
            message=message,
            internal_message=internal_message,
            details=details,
            cause=cause,
        )


# Convenience error factory functions

def invalid_image_error(
    message: str = "Invalid image provided",
    internal_message: Optional[str] = None,
    cause: Optional[Exception] = None,
) -> ClientError:
    """Create an invalid image error."""
    return ClientError(
        code=ErrorCode.INVALID_IMAGE,
        message=message,
        internal_message=internal_message,
        cause=cause,
    )


def validation_error(
    message: str,
    field: Optional[str] = None,
    internal_message: Optional[str] = None,
) -> ClientError:
    """Create a validation error."""
    details = {"field": field} if field else None
    return ClientError(
        code=ErrorCode.VALIDATION_FAILED,
        message=message,
        internal_message=internal_message,
        details=details,
    )


def model_inference_error(
    message: str = "Model inference failed",
    internal_message: Optional[str] = None,
    cause: Optional[Exception] = None,
) -> ServerError:
    """Create a model inference error."""
    return ServerError(
        code=ErrorCode.MODEL_INFERENCE_FAILED,
        message=message,
        internal_message=internal_message,
        cause=cause,
    )


def external_service_timeout(
    service: str,
    internal_message: Optional[str] = None,
    cause: Optional[Exception] = None,
) -> TransientError:
    """Create an external service timeout error."""
    return TransientError(
        code=ErrorCode.EXTERNAL_SERVICE_TIMEOUT,
        message=f"Service temporarily unavailable: {service}",
        internal_message=internal_message,
        details={"service": service},
        cause=cause,
    )


class ErrorHandler:
    """Centralized error handler with fault isolation.
    
    Requirements: 8.2, 8.3, 8.4, 8.5 - Fault isolation and sanitization.
    """
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """Initialize error handler.
        
        Args:
            logger: Logger instance for error logging
        """
        self._logger = logger or logging.getLogger(__name__)
    
    def handle(self, error: Exception) -> tuple[dict[str, Any], int]:
        """Handle an exception and return sanitized response.
        
        Args:
            error: Exception to handle
            
        Returns:
            Tuple of (response_dict, http_status_code)
        """
        if isinstance(error, AppError):
            return self._handle_app_error(error)
        
        return self._handle_unknown_error(error)
    
    def _handle_app_error(self, error: AppError) -> tuple[dict[str, Any], int]:
        """Handle a known application error.
        
        Requirement: 8.4 - Log full error context internally.
        """
        # Log with full context
        log_context = error.to_log_context()
        
        if error.category == ErrorCategory.CLIENT_ERROR:
            self._logger.warning(
                f"Client error: {error.code.value} - {error.message}",
                extra={"error_context": log_context},
            )
        else:
            self._logger.error(
                f"Application error: {error.code.value} - {error.message}",
                extra={"error_context": log_context},
                exc_info=error.cause,
            )
        
        return error.to_response(), error.http_status
    
    def _handle_unknown_error(self, error: Exception) -> tuple[dict[str, Any], int]:
        """Handle an unknown/unexpected error.
        
        Requirement: 8.3 - Not expose internal details to clients.
        """
        # Log full details including stack trace
        self._logger.exception(
            f"Unexpected error: {type(error).__name__}",
            extra={
                "error_type": type(error).__name__,
                "error_message": str(error),
            },
        )
        
        # Return generic error response
        response = {
            "status": -1,
            "errorCode": ErrorCode.UNKNOWN_ERROR.value,
            "message": "An unexpected error occurred",
        }
        
        if request_id := get_current_request_id():
            response["requestId"] = request_id
        
        return response, 500


# Module-level error handler instance
_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """Get the global error handler instance."""
    global _error_handler
    if _error_handler is None:
        _error_handler = ErrorHandler()
    return _error_handler


def handle_error(error: Exception) -> tuple[dict[str, Any], int]:
    """Handle an error using the global error handler.
    
    Args:
        error: Exception to handle
        
    Returns:
        Tuple of (response_dict, http_status_code)
    """
    return get_error_handler().handle(error)


__all__ = [
    # Enums
    "ErrorCategory",
    "ErrorCode",
    # Base classes
    "AppError",
    "ClientError",
    "ServerError",
    "TransientError",
    # Factory functions
    "invalid_image_error",
    "validation_error",
    "model_inference_error",
    "external_service_timeout",
    # Handler
    "ErrorHandler",
    "get_error_handler",
    "handle_error",
]
