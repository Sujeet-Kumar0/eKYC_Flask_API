"""Startup validation for application initialization.

Validates all required components before accepting traffic.

Requirements: 19.1-19.5 - Startup validation and fail-fast.
"""

from __future__ import annotations

import sys
import time
import traceback
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

from kyc_api.infrastructure.logging.structured_logger import get_logger

logger = get_logger(__name__)


class ValidationStatus(Enum):
    """Status of a validation check."""
    
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    WARNING = "warning"


@dataclass
class ValidationResult:
    """Result of a single validation check."""
    
    name: str
    status: ValidationStatus
    message: str = ""
    duration_ms: float = 0.0
    details: Optional[dict[str, Any]] = None
    
    @property
    def passed(self) -> bool:
        """Check if validation passed."""
        return self.status in (ValidationStatus.PASSED, ValidationStatus.WARNING)


@dataclass
class StartupReport:
    """Complete startup validation report."""
    
    results: list[ValidationResult] = field(default_factory=list)
    total_duration_ms: float = 0.0
    started_at: str = ""
    
    @property
    def all_passed(self) -> bool:
        """Check if all validations passed."""
        return all(r.passed for r in self.results)
    
    @property
    def failed_validations(self) -> list[ValidationResult]:
        """Get list of failed validations."""
        return [r for r in self.results if not r.passed]
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for logging."""
        return {
            "all_passed": self.all_passed,
            "total_duration_ms": round(self.total_duration_ms, 2),
            "started_at": self.started_at,
            "validations": [
                {
                    "name": r.name,
                    "status": r.status.value,
                    "message": r.message,
                    "duration_ms": round(r.duration_ms, 2),
                }
                for r in self.results
            ],
        }


class StartupError(Exception):
    """Error raised when startup validation fails."""
    
    def __init__(self, message: str, report: StartupReport):
        super().__init__(message)
        self.report = report


class StartupValidator:
    """Validates application startup requirements.
    
    Requirements:
    - 19.1: Validate ML models loaded
    - 19.2: Validate singleton services initialized
    - 19.3: Validate configuration
    - 19.4: Validate external service connectivity
    - 19.5: Fail-fast on validation failure
    """
    
    def __init__(self) -> None:
        """Initialize startup validator."""
        self._validators: list[tuple[str, Callable[[], ValidationResult]]] = []
        self._report: Optional[StartupReport] = None
    
    def register(
        self,
        name: str,
        validator: Callable[[], ValidationResult],
    ) -> None:
        """Register a validation check.
        
        Args:
            name: Name of the validation
            validator: Function that performs validation
        """
        self._validators.append((name, validator))
    
    def validate_all(self, fail_fast: bool = True) -> StartupReport:
        """Run all registered validations.
        
        Args:
            fail_fast: Exit immediately on first failure
            
        Returns:
            Complete validation report
            
        Raises:
            StartupError: If validation fails and fail_fast is True
        """
        from datetime import datetime, timezone
        
        start_time = time.perf_counter()
        results: list[ValidationResult] = []
        
        report = StartupReport(
            started_at=datetime.now(timezone.utc).isoformat(),
        )
        
        logger.info("Starting startup validation")
        
        for name, validator in self._validators:
            result = self._run_validation(name, validator)
            results.append(result)
            
            if not result.passed:
                logger.error(
                    f"Startup validation failed: {name}",
                    extra={"extra": {"message": result.message}}
                )
                
                if fail_fast:
                    report.results = results
                    report.total_duration_ms = (time.perf_counter() - start_time) * 1000
                    self._report = report
                    raise StartupError(
                        f"Startup validation failed: {name} - {result.message}",
                        report,
                    )
            else:
                logger.info(
                    f"Startup validation passed: {name}",
                    extra={"extra": {"duration_ms": round(result.duration_ms, 2)}}
                )
        
        report.results = results
        report.total_duration_ms = (time.perf_counter() - start_time) * 1000
        self._report = report
        
        if report.all_passed:
            logger.info(
                "All startup validations passed",
                extra={"extra": report.to_dict()}
            )
        else:
            logger.error(
                "Startup validation completed with failures",
                extra={"extra": report.to_dict()}
            )
        
        return report
    
    def _run_validation(
        self,
        name: str,
        validator: Callable[[], ValidationResult],
    ) -> ValidationResult:
        """Run a single validation with timing and error handling.
        
        Args:
            name: Validation name
            validator: Validation function
            
        Returns:
            Validation result
        """
        start = time.perf_counter()
        
        try:
            result = validator()
            result.duration_ms = (time.perf_counter() - start) * 1000
            return result
        except Exception as e:
            duration = (time.perf_counter() - start) * 1000
            return ValidationResult(
                name=name,
                status=ValidationStatus.FAILED,
                message=f"Validation raised exception: {e}",
                duration_ms=duration,
                details={"exception": str(e), "traceback": traceback.format_exc()},
            )
    
    def get_report(self) -> Optional[StartupReport]:
        """Get the last validation report."""
        return self._report
    
    # Built-in validators
    
    def validate_configuration(self) -> ValidationResult:
        """Validate application configuration.
        
        Requirement 19.3: Validate configuration.
        """
        try:
            from kyc_api.infrastructure.config import get_settings
            settings = get_settings()
            
            # Check required settings
            required_attrs = ["environment", "log_level"]
            missing = [attr for attr in required_attrs if not hasattr(settings, attr)]
            
            if missing:
                return ValidationResult(
                    name="configuration",
                    status=ValidationStatus.FAILED,
                    message=f"Missing required settings: {missing}",
                )
            
            return ValidationResult(
                name="configuration",
                status=ValidationStatus.PASSED,
                message="Configuration loaded successfully",
                details={"environment": settings.environment},
            )
        except Exception as e:
            return ValidationResult(
                name="configuration",
                status=ValidationStatus.FAILED,
                message=f"Failed to load configuration: {e}",
            )
    
    def validate_models(self) -> ValidationResult:
        """Validate ML models are loaded.
        
        Requirement 19.1: Validate ML models loaded.
        """
        try:
            from kyc_api.infrastructure.ml import ModelRegistry
            registry = ModelRegistry()
            
            if not registry.is_ready():
                return ValidationResult(
                    name="models",
                    status=ValidationStatus.FAILED,
                    message="ModelRegistry not initialized",
                )
            
            load_times = registry.get_load_times()
            return ValidationResult(
                name="models",
                status=ValidationStatus.PASSED,
                message=f"All {len(load_times)} models loaded",
                details={"load_times_ms": load_times},
            )
        except ImportError:
            return ValidationResult(
                name="models",
                status=ValidationStatus.SKIPPED,
                message="ModelRegistry not available",
            )
        except Exception as e:
            return ValidationResult(
                name="models",
                status=ValidationStatus.FAILED,
                message=f"Model validation failed: {e}",
            )
    
    def validate_text_extractor(self) -> ValidationResult:
        """Validate text extractor service.
        
        Requirement 19.2: Validate singleton services.
        """
        try:
            from kyc_api.infrastructure.ocr import TextExtractorService
            service = TextExtractorService()
            
            if not service.is_ready():
                return ValidationResult(
                    name="text_extractor",
                    status=ValidationStatus.WARNING,
                    message="TextExtractorService not configured (OCR adapter missing)",
                )
            
            return ValidationResult(
                name="text_extractor",
                status=ValidationStatus.PASSED,
                message="TextExtractorService ready",
            )
        except ImportError:
            return ValidationResult(
                name="text_extractor",
                status=ValidationStatus.SKIPPED,
                message="TextExtractorService not available",
            )
        except Exception as e:
            return ValidationResult(
                name="text_extractor",
                status=ValidationStatus.FAILED,
                message=f"TextExtractor validation failed: {e}",
            )
    
    def validate_address_lookup(self) -> ValidationResult:
        """Validate address lookup service.
        
        Requirement 19.2: Validate singleton services.
        """
        try:
            from kyc_api.infrastructure.external import AddressLookupService
            service = AddressLookupService()
            
            if not service.is_ready():
                return ValidationResult(
                    name="address_lookup",
                    status=ValidationStatus.WARNING,
                    message="AddressLookupService not configured",
                )
            
            return ValidationResult(
                name="address_lookup",
                status=ValidationStatus.PASSED,
                message="AddressLookupService ready",
            )
        except ImportError:
            return ValidationResult(
                name="address_lookup",
                status=ValidationStatus.SKIPPED,
                message="AddressLookupService not available",
            )
        except Exception as e:
            return ValidationResult(
                name="address_lookup",
                status=ValidationStatus.FAILED,
                message=f"AddressLookup validation failed: {e}",
            )


# Global validator instance
_startup_validator: Optional[StartupValidator] = None


def get_startup_validator() -> StartupValidator:
    """Get the global startup validator instance."""
    global _startup_validator
    if _startup_validator is None:
        _startup_validator = StartupValidator()
        # Register default validators
        _startup_validator.register("configuration", _startup_validator.validate_configuration)
        _startup_validator.register("models", _startup_validator.validate_models)
        _startup_validator.register("text_extractor", _startup_validator.validate_text_extractor)
        _startup_validator.register("address_lookup", _startup_validator.validate_address_lookup)
    return _startup_validator


def validate_startup(fail_fast: bool = True) -> StartupReport:
    """Run startup validation.
    
    Convenience function for running startup validation.
    
    Args:
        fail_fast: Exit on first failure
        
    Returns:
        Validation report
    """
    return get_startup_validator().validate_all(fail_fast=fail_fast)


def fail_fast_exit(report: StartupReport) -> None:
    """Exit with descriptive error on validation failure.
    
    Requirement 19.5: Fail-fast behavior.
    
    Args:
        report: Validation report
    """
    if report.all_passed:
        return
    
    logger.critical(
        "Application startup failed - exiting",
        extra={"extra": report.to_dict()}
    )
    
    # Print to stderr for visibility
    print("\n" + "=" * 60, file=sys.stderr)
    print("STARTUP VALIDATION FAILED", file=sys.stderr)
    print("=" * 60, file=sys.stderr)
    
    for result in report.failed_validations:
        print(f"\n❌ {result.name}: {result.message}", file=sys.stderr)
        if result.details:
            for key, value in result.details.items():
                print(f"   {key}: {value}", file=sys.stderr)
    
    print("\n" + "=" * 60, file=sys.stderr)
    sys.exit(1)
