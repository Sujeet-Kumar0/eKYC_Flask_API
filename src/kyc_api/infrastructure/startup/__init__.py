"""Startup validation infrastructure.

Provides startup validation, fail-fast behavior, and metrics tracking.

Requirements: 19.1-19.5, 19.10, 19.11 - Startup validation and metrics.
"""

from kyc_api.infrastructure.startup.metrics import (
    StartupMetrics,
    StartupTracker,
    get_startup_tracker,
    reset_startup_tracker,
)
from kyc_api.infrastructure.startup.validator import (
    StartupError,
    StartupReport,
    StartupValidator,
    ValidationResult,
    ValidationStatus,
    fail_fast_exit,
    get_startup_validator,
    validate_startup,
)

__all__ = [
    # Validator
    "StartupValidator",
    "StartupError",
    "StartupReport",
    "ValidationResult",
    "ValidationStatus",
    "get_startup_validator",
    "validate_startup",
    "fail_fast_exit",
    # Metrics
    "StartupMetrics",
    "StartupTracker",
    "get_startup_tracker",
    "reset_startup_tracker",
]
