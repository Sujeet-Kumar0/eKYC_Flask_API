"""Health check and maintenance blueprint.

Provides liveness, readiness, and maintenance endpoints.

Requirements: 6.11, 19.6, 19.7 - Health checks and log download.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Optional

from flask import Blueprint, Response, jsonify, request, send_file

from kyc_api.infrastructure.logging.structured_logger import get_logger

logger = get_logger(__name__)

# Create blueprint
health_bp = Blueprint("health", __name__)


class HealthStatus(Enum):
    """Health check status values."""
    
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"


@dataclass
class ComponentHealth:
    """Health status for a single component."""
    
    name: str
    status: HealthStatus
    message: str = ""
    latency_ms: Optional[float] = None
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON response."""
        result = {
            "name": self.name,
            "status": self.status.value,
        }
        if self.message:
            result["message"] = self.message
        if self.latency_ms is not None:
            result["latency_ms"] = round(self.latency_ms, 2)
        return result


@dataclass
class HealthCheckResult:
    """Complete health check result."""
    
    status: HealthStatus
    components: list[ComponentHealth]
    timestamp: str
    version: str = "1.0.0"
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON response."""
        return {
            "status": self.status.value,
            "timestamp": self.timestamp,
            "version": self.version,
            "components": [c.to_dict() for c in self.components],
        }


class HealthChecker:
    """Health checker for application components.
    
    Requirements: 19.6, 19.7 - Liveness and readiness checks.
    """
    
    def __init__(self) -> None:
        """Initialize health checker."""
        self._model_registry: Any = None
        self._text_extractor: Any = None
        self._address_lookup: Any = None
        self._file_logging: Any = None
        self._startup_time: Optional[float] = None
    
    def configure(
        self,
        model_registry: Any = None,
        text_extractor: Any = None,
        address_lookup: Any = None,
        file_logging: Any = None,
    ) -> None:
        """Configure health checker with service references.
        
        Args:
            model_registry: ModelRegistry singleton
            text_extractor: TextExtractorService singleton
            address_lookup: AddressLookupService singleton
            file_logging: FileLoggingService singleton
        """
        self._model_registry = model_registry
        self._text_extractor = text_extractor
        self._address_lookup = address_lookup
        self._file_logging = file_logging
        self._startup_time = time.time()
    
    def check_liveness(self) -> dict[str, Any]:
        """Simple liveness check - is the process running?
        
        Requirement 19.6: Liveness endpoint.
        
        Returns:
            Simple status response
        """
        return {
            "status": "alive",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    
    def check_readiness(self) -> HealthCheckResult:
        """Full readiness check - are all components ready?
        
        Requirement 19.7: Readiness endpoint.
        
        Returns:
            Complete health check result
        """
        from datetime import datetime, timezone
        
        components: list[ComponentHealth] = []
        overall_status = HealthStatus.HEALTHY
        
        # Check model registry
        if self._model_registry is not None:
            start = time.perf_counter()
            try:
                if self._model_registry.is_ready():
                    components.append(ComponentHealth(
                        name="models",
                        status=HealthStatus.HEALTHY,
                        latency_ms=(time.perf_counter() - start) * 1000,
                    ))
                else:
                    components.append(ComponentHealth(
                        name="models",
                        status=HealthStatus.UNHEALTHY,
                        message="Models not loaded",
                    ))
                    overall_status = HealthStatus.UNHEALTHY
            except Exception as e:
                components.append(ComponentHealth(
                    name="models",
                    status=HealthStatus.UNHEALTHY,
                    message=str(e),
                ))
                overall_status = HealthStatus.UNHEALTHY
        
        # Check text extractor
        if self._text_extractor is not None:
            try:
                if self._text_extractor.is_ready():
                    components.append(ComponentHealth(
                        name="text_extractor",
                        status=HealthStatus.HEALTHY,
                    ))
                else:
                    components.append(ComponentHealth(
                        name="text_extractor",
                        status=HealthStatus.DEGRADED,
                        message="Service not configured",
                    ))
                    if overall_status == HealthStatus.HEALTHY:
                        overall_status = HealthStatus.DEGRADED
            except Exception as e:
                components.append(ComponentHealth(
                    name="text_extractor",
                    status=HealthStatus.UNHEALTHY,
                    message=str(e),
                ))
                overall_status = HealthStatus.UNHEALTHY
        
        # Check address lookup
        if self._address_lookup is not None:
            try:
                if self._address_lookup.is_ready():
                    components.append(ComponentHealth(
                        name="address_lookup",
                        status=HealthStatus.HEALTHY,
                    ))
                else:
                    components.append(ComponentHealth(
                        name="address_lookup",
                        status=HealthStatus.DEGRADED,
                        message="Service not configured",
                    ))
                    if overall_status == HealthStatus.HEALTHY:
                        overall_status = HealthStatus.DEGRADED
            except Exception as e:
                components.append(ComponentHealth(
                    name="address_lookup",
                    status=HealthStatus.UNHEALTHY,
                    message=str(e),
                ))
                overall_status = HealthStatus.UNHEALTHY
        
        return HealthCheckResult(
            status=overall_status,
            components=components,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )


# Global health checker instance
_health_checker: Optional[HealthChecker] = None


def get_health_checker() -> HealthChecker:
    """Get the global health checker instance."""
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker()
    return _health_checker


@health_bp.route("/health", methods=["GET"])
def liveness() -> tuple[Response, int]:
    """Liveness probe endpoint.
    
    Requirement 19.6: Simple check that process is running.
    
    Returns:
        JSON response with alive status
    """
    result = get_health_checker().check_liveness()
    return jsonify(result), 200


@health_bp.route("/ready", methods=["GET"])
def readiness() -> tuple[Response, int]:
    """Readiness probe endpoint.
    
    Requirement 19.7: Full check of all components.
    
    Returns:
        JSON response with component health status
    """
    result = get_health_checker().check_readiness()
    status_code = 200 if result.status == HealthStatus.HEALTHY else 503
    return jsonify(result.to_dict()), status_code


@health_bp.route("/getLogs", methods=["GET"])
def download_logs() -> Response:
    """Download application logs as ZIP archive.
    
    Requirement 6.11: Log download functionality.
    
    Returns:
        ZIP file containing all log files
    """
    logger.info(
        "Log download requested",
        extra={"extra": {"remote_addr": request.remote_addr}}
    )
    
    try:
        # Try to get FileLoggingService
        from kyc_api.infrastructure.logging.file_logging import FileLoggingService
        
        file_logging = FileLoggingService()
        zip_path = file_logging.download_logs_as_zip()
        
        logger.info(
            "Sending log archive",
            extra={"extra": {"zip_path": str(zip_path)}}
        )
        
        return send_file(
            zip_path,
            as_attachment=True,
            download_name="logs.zip",
            mimetype="application/zip",
        )
    except ImportError:
        logger.warning("FileLoggingService not available")
        return jsonify({
            "status": -1,
            "message": "Log download not available",
        }), 503
    except Exception as e:
        logger.error(f"Failed to create log archive: {e}")
        return jsonify({
            "status": -1,
            "message": "Failed to create log archive",
        }), 500
