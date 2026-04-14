"""Infrastructure layer for KYC API.

This layer contains implementations of external service adapters,
configuration management, logging, metrics, and error handling.

The infrastructure layer implements interfaces (ports) defined in
the application layer and provides concrete implementations for:
- Configuration and secrets management
- Structured logging with file persistence
- Error handling and fault isolation
- ML model adapters (YOLO, classification, segmentation)
- External service adapters (GCP Vision, AWS Rekognition, DeepFace)
- Metrics emission

Requirements: 4.1, 4.7 - Infrastructure layer separation.
"""

# Re-export commonly used components for convenience
from kyc_api.infrastructure.config import (
    Settings,
    get_settings,
    validate_settings_at_startup,
    mask_sensitive_data,
)
from kyc_api.infrastructure.errors import (
    AppError,
    ClientError,
    ErrorCategory,
    ErrorCode,
    ErrorHandler,
    ServerError,
    TransientError,
    handle_error,
)
from kyc_api.infrastructure.logging import (
    FileLoggingService,
    RequestContext,
    configure_file_logging,
    configure_root_logger,
    get_logger,
)
from kyc_api.infrastructure.memory import (
    ImageProcessingContext,
    InferenceContext,
    MemoryTracker,
    RequestMemoryContext,
    TensorContext,
    cleanup_cuda_cache,
    force_garbage_collection,
)
from kyc_api.infrastructure.security import (
    ImageValidationResult,
    InputSanitizer,
    SanitizationResult,
    sanitize_string,
    validate_base64_image,
    validate_image_url,
)

__all__ = [
    # Config
    "Settings",
    "get_settings",
    "validate_settings_at_startup",
    "mask_sensitive_data",
    # Errors
    "AppError",
    "ClientError",
    "ErrorCategory",
    "ErrorCode",
    "ErrorHandler",
    "ServerError",
    "TransientError",
    "handle_error",
    # Logging
    "FileLoggingService",
    "RequestContext",
    "configure_file_logging",
    "configure_root_logger",
    "get_logger",
    # Memory
    "ImageProcessingContext",
    "InferenceContext",
    "MemoryTracker",
    "RequestMemoryContext",
    "TensorContext",
    "cleanup_cuda_cache",
    "force_garbage_collection",
    # Security
    "ImageValidationResult",
    "InputSanitizer",
    "SanitizationResult",
    "sanitize_string",
    "validate_base64_image",
    "validate_image_url",
]
