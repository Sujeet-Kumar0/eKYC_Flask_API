"""Schema validation middleware for Flask.

Validates incoming requests against OpenAPI/JSON schemas.

Requirements: 9.1, 9.3 - Request validation and descriptive errors.
"""

from __future__ import annotations

import json
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Optional, TypeVar

from flask import Flask, Response, jsonify, request

from kyc_api.infrastructure.errors import ClientError, ErrorCode
from kyc_api.infrastructure.logging.structured_logger import get_logger

logger = get_logger(__name__)

# Type variable for decorated functions
F = TypeVar("F", bound=Callable[..., Any])


class ValidationError(ClientError):
    """Validation error with field-level details."""
    
    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        errors: Optional[list[dict[str, Any]]] = None,
    ):
        details = {}
        if field:
            details["field"] = field
        if errors:
            details["validation_errors"] = errors
        
        super().__init__(
            code=ErrorCode.VALIDATION_FAILED,
            message=message,
            details=details if details else None,
        )


class SchemaValidator:
    """JSON Schema validator for request payloads.
    
    Requirements:
    - 9.1: Validate all inputs against defined schemas
    - 9.3: Return descriptive validation errors
    """
    
    def __init__(self):
        """Initialize validator."""
        self._schemas: dict[str, dict[str, Any]] = {}
        self._jsonschema_available = False
        
        try:
            import jsonschema
            self._jsonschema = jsonschema
            self._jsonschema_available = True
        except ImportError:
            logger.warning(
                "jsonschema not installed, schema validation disabled"
            )
    
    def register_schema(self, name: str, schema: dict[str, Any]) -> None:
        """Register a JSON schema for validation.
        
        Args:
            name: Schema identifier
            schema: JSON Schema definition
        """
        self._schemas[name] = schema
        logger.debug(f"Registered schema: {name}")
    
    def load_schemas_from_file(self, path: Path) -> None:
        """Load schemas from an OpenAPI spec file.
        
        Args:
            path: Path to OpenAPI spec file
        """
        if not path.exists():
            logger.warning(f"Schema file not found: {path}")
            return
        
        with open(path) as f:
            spec = json.load(f)
        
        # Extract schemas from OpenAPI components
        schemas = spec.get("components", {}).get("schemas", {})
        for name, schema in schemas.items():
            self.register_schema(name, schema)
        
        logger.info(f"Loaded {len(schemas)} schemas from {path}")
    
    def validate(
        self,
        data: Any,
        schema_name: str,
    ) -> list[dict[str, str]]:
        """Validate data against a registered schema.
        
        Args:
            data: Data to validate
            schema_name: Name of registered schema
            
        Returns:
            List of validation errors (empty if valid)
        """
        if not self._jsonschema_available:
            return []
        
        schema = self._schemas.get(schema_name)
        if schema is None:
            logger.warning(f"Schema not found: {schema_name}")
            return []
        
        errors = []
        validator = self._jsonschema.Draft7Validator(schema)
        
        for error in validator.iter_errors(data):
            error_detail = {
                "path": ".".join(str(p) for p in error.absolute_path) or "root",
                "message": error.message,
            }
            if error.validator:
                error_detail["validator"] = error.validator
            errors.append(error_detail)
        
        return errors
    
    def validate_or_raise(
        self,
        data: Any,
        schema_name: str,
    ) -> None:
        """Validate data and raise ValidationError if invalid.
        
        Args:
            data: Data to validate
            schema_name: Name of registered schema
            
        Raises:
            ValidationError: If validation fails
        """
        errors = self.validate(data, schema_name)
        if errors:
            # Create user-friendly message
            if len(errors) == 1:
                message = f"Validation failed: {errors[0]['message']}"
            else:
                message = f"Validation failed with {len(errors)} errors"
            
            raise ValidationError(
                message=message,
                errors=errors,
            )


# Global validator instance
_validator: Optional[SchemaValidator] = None


def get_validator() -> SchemaValidator:
    """Get the global schema validator instance."""
    global _validator
    if _validator is None:
        _validator = SchemaValidator()
    return _validator


def validate_json_request(
    required_fields: Optional[list[str]] = None,
    schema_name: Optional[str] = None,
) -> Callable[[F], F]:
    """Decorator to validate JSON request body.
    
    Args:
        required_fields: List of required field names
        schema_name: Optional schema name for full validation
        
    Returns:
        Decorator function
    """
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            # Check content type
            if not request.is_json:
                raise ValidationError(
                    message="Request must be JSON",
                    field="Content-Type",
                )
            
            # Parse JSON body
            try:
                data = request.get_json(force=True)
            except Exception as e:
                raise ValidationError(
                    message="Invalid JSON in request body",
                ) from e
            
            if data is None:
                raise ValidationError(message="Request body is empty")
            
            # Check required fields
            if required_fields:
                missing = [f for f in required_fields if f not in data]
                if missing:
                    raise ValidationError(
                        message=f"Missing required fields: {', '.join(missing)}",
                        errors=[
                            {"path": field, "message": "Field is required"}
                            for field in missing
                        ],
                    )
            
            # Validate against schema if provided
            if schema_name:
                get_validator().validate_or_raise(data, schema_name)
            
            return func(*args, **kwargs)
        
        return wrapper  # type: ignore
    
    return decorator


def validate_image_request(
    image_field: str = "image",
    allow_url: bool = True,
    allow_base64: bool = True,
    max_size_mb: float = 10.0,
) -> Callable[[F], F]:
    """Decorator to validate image request payload.
    
    Args:
        image_field: Name of the image field in request
        allow_url: Whether to allow URL-based images
        allow_base64: Whether to allow base64-encoded images
        max_size_mb: Maximum image size in MB
        
    Returns:
        Decorator function
    """
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            if not request.is_json:
                raise ValidationError(
                    message="Request must be JSON",
                    field="Content-Type",
                )
            
            data = request.get_json(force=True)
            if data is None:
                raise ValidationError(message="Request body is empty")
            
            image_data = data.get(image_field)
            if not image_data:
                raise ValidationError(
                    message=f"Missing required field: {image_field}",
                    field=image_field,
                )
            
            # Check if it's a URL or base64
            is_url = isinstance(image_data, str) and (
                image_data.startswith("http://") or
                image_data.startswith("https://")
            )
            
            if is_url and not allow_url:
                raise ValidationError(
                    message="URL-based images are not allowed",
                    field=image_field,
                )
            
            if not is_url and not allow_base64:
                raise ValidationError(
                    message="Base64-encoded images are not allowed",
                    field=image_field,
                )
            
            # Check base64 size (rough estimate)
            if not is_url:
                # Base64 is ~4/3 the size of binary
                estimated_size_mb = len(image_data) * 3 / 4 / (1024 * 1024)
                if estimated_size_mb > max_size_mb:
                    raise ValidationError(
                        message=f"Image exceeds maximum size of {max_size_mb}MB",
                        field=image_field,
                    )
            
            return func(*args, **kwargs)
        
        return wrapper  # type: ignore
    
    return decorator


class SchemaValidationMiddleware:
    """Middleware for automatic request/response schema validation."""
    
    def __init__(
        self,
        app: Optional[Flask] = None,
        openapi_spec_path: Optional[Path] = None,
    ):
        """Initialize middleware.
        
        Args:
            app: Flask application instance
            openapi_spec_path: Path to OpenAPI spec file
        """
        self.app = app
        self.validator = get_validator()
        
        if openapi_spec_path:
            self.validator.load_schemas_from_file(openapi_spec_path)
        
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app: Flask) -> None:
        """Initialize middleware with Flask app.
        
        Args:
            app: Flask application instance
        """
        # Register error handler for validation errors
        @app.errorhandler(ValidationError)
        def handle_validation_error(error: ValidationError) -> tuple[Response, int]:
            response = jsonify(error.to_response())
            return response, error.http_status
