"""Infrastructure logging module.

Provides structured logging with JSON output, file persistence,
crash safety, and distributed tracing support.

Requirements: 6.1-6.16, 7.5, 7.6
"""

from kyc_api.infrastructure.logging.correlation import (
    DistributedTracer,
    RequestContext,
    TraceContext,
    get_current_client_id,
    get_current_correlation_id,
    get_current_request_id,
    get_current_trace_context,
    run_with_context,
)
from kyc_api.infrastructure.logging.file_logging import (
    CrashSafeFileHandler,
    FileLoggingService,
    configure_file_logging,
    get_file_logging_service,
)
from kyc_api.infrastructure.logging.structured_logger import (
    LogContext,
    LoggerAdapter,
    StructuredFormatter,
    TextFormatter,
    client_id_var,
    configure_root_logger,
    correlation_id_var,
    get_formatter,
    get_logger,
    get_logger_with_context,
    request_id_var,
    span_id_var,
    trace_id_var,
)

__all__ = [
    # Structured Logger
    "LogContext",
    "LoggerAdapter",
    "StructuredFormatter",
    "TextFormatter",
    "get_formatter",
    "get_logger",
    "get_logger_with_context",
    "configure_root_logger",
    # Context Variables
    "request_id_var",
    "client_id_var",
    "correlation_id_var",
    "trace_id_var",
    "span_id_var",
    # Correlation
    "DistributedTracer",
    "RequestContext",
    "TraceContext",
    "get_current_request_id",
    "get_current_correlation_id",
    "get_current_client_id",
    "get_current_trace_context",
    "run_with_context",
    # File Logging
    "CrashSafeFileHandler",
    "FileLoggingService",
    "configure_file_logging",
    "get_file_logging_service",
]
