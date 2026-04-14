"""Error handling middleware for Flask.

Integrates centralized error handler with Flask application.

Requirements: 8.2, 8.3, 8.4, 8.5 - Centralized error handling.
"""

from __future__ import annotations

from typing import Any, Optional, Union

from flask import Flask, Response, jsonify
from werkzeug.exceptions import HTTPException

from kyc_api.infrastructure.errors import (
    AppError,
    ClientError,
    ErrorCode,
    ErrorHandler,
    ServerError,
    TransientError,
    get_error_handler,
)
from kyc_api.infrastructure.logging.structured_logger import get_logger

logger = get_logger(__name__)


class ErrorHandlingMiddleware:
    """Middleware for centralized error handling in Flask.
    
    Requirements:
    - 8.2: Centralized error handler with fault isolation
    - 8.3: Not expose internal details to clients
    - 8.4: Log full error context internally
    - 8.5: Include request-id in error responses
    """
    
    def __init__(
        self,
        app: Optional[Flask] = None,
        error_handler: Optional[ErrorHandler] = None,
    ):
        """Initialize middleware.
        
        Args:
            app: Flask application instance
            error_handler: Custom error handler (uses global if not provided)
        """
        self.app = app
        self.error_handler = error_handler or get_error_handler()
        
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app: Flask) -> None:
        """Initialize middleware with Flask app.
        
        Args:
            app: Flask application instance
        """
        # Register handlers for all error types
        app.register_error_handler(AppError, self._handle_app_error)
        app.register_error_handler(HTTPException, self._handle_http_exception)
        app.register_error_handler(Exception, self._handle_generic_exception)
    
    def _handle_app_error(
        self,
        error: AppError,
    ) -> tuple[Response, int]:
        """Handle application-specific errors.
        
        Args:
            error: Application error
            
        Returns:
            Tuple of (response, status_code)
        """
        response_data, status_code = self.error_handler.handle(error)
        return jsonify(response_data), status_code
    
    def _handle_http_exception(
        self,
        error: HTTPException,
    ) -> tuple[Response, int]:
        """Handle Werkzeug HTTP exceptions.
        
        Args:
            error: HTTP exception
            
        Returns:
            Tuple of (response, status_code)
        """
        # Map HTTP exceptions to our error taxonomy
        status_code = error.code or 500
        
        if 400 <= status_code < 500:
            app_error = ClientError(
                code=self._map_http_to_error_code(status_code),
                message=error.description or "Client error",
                internal_message=str(error),
            )
        else:
            app_error = ServerError(
                code=ErrorCode.INTERNAL_ERROR,
                message="An unexpected error occurred",
                internal_message=str(error),
            )
        
        response_data, _ = self.error_handler.handle(app_error)
        return jsonify(response_data), status_code
    
    def _handle_generic_exception(
        self,
        error: Exception,
    ) -> tuple[Response, int]:
        """Handle unexpected exceptions.
        
        Requirement 8.3: Not expose internal details to clients.
        
        Args:
            error: Generic exception
            
        Returns:
            Tuple of (response, status_code)
        """
        response_data, status_code = self.error_handler.handle(error)
        return jsonify(response_data), status_code
    
    @staticmethod
    def _map_http_to_error_code(status_code: int) -> ErrorCode:
        """Map HTTP status code to error code.
        
        Args:
            status_code: HTTP status code
            
        Returns:
            Corresponding error code
        """
        mapping = {
            400: ErrorCode.INVALID_REQUEST_FORMAT,
            401: ErrorCode.UNAUTHORIZED,
            403: ErrorCode.FORBIDDEN,
            404: ErrorCode.UNSUPPORTED_OPERATION,
            405: ErrorCode.UNSUPPORTED_OPERATION,
            413: ErrorCode.INVALID_IMAGE_SIZE,
            415: ErrorCode.INVALID_REQUEST_FORMAT,
            422: ErrorCode.VALIDATION_FAILED,
            429: ErrorCode.RATE_LIMITED,
            500: ErrorCode.INTERNAL_ERROR,
            502: ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
            503: ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
            504: ErrorCode.EXTERNAL_SERVICE_TIMEOUT,
        }
        return mapping.get(status_code, ErrorCode.UNKNOWN_ERROR)


def create_error_response(
    error: Union[AppError, Exception],
    error_handler: Optional[ErrorHandler] = None,
) -> tuple[dict[str, Any], int]:
    """Create error response from exception.
    
    Utility function for manual error handling in routes.
    
    Args:
        error: Exception to handle
        error_handler: Optional custom error handler
        
    Returns:
        Tuple of (response_dict, status_code)
    """
    handler = error_handler or get_error_handler()
    return handler.handle(error)
