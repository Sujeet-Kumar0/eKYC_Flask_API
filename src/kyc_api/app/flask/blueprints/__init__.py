"""Flask blueprints for API endpoints.

Provides blueprints for:
- Health checks and maintenance
- Aadhaar OCR extraction and masking
- PAN OCR extraction
- Face matching

Requirements: 4.6, 6.11, 19.6, 19.7
"""

from kyc_api.app.flask.blueprints.aadhaar_bp import (
    aadhaar_bp,
    configure_aadhaar_blueprint,
)
from kyc_api.app.flask.blueprints.face_match_bp import (
    configure_face_match_blueprint,
    face_match_bp,
)
from kyc_api.app.flask.blueprints.health_bp import (
    ComponentHealth,
    HealthCheckResult,
    HealthChecker,
    HealthStatus,
    get_health_checker,
    health_bp,
)
from kyc_api.app.flask.blueprints.pan_bp import configure_pan_blueprint, pan_bp

__all__ = [
    # Health blueprint
    "health_bp",
    "HealthStatus",
    "ComponentHealth",
    "HealthCheckResult",
    "HealthChecker",
    "get_health_checker",
    # Aadhaar blueprint
    "aadhaar_bp",
    "configure_aadhaar_blueprint",
    # PAN blueprint
    "pan_bp",
    "configure_pan_blueprint",
    # Face matching blueprint
    "face_match_bp",
    "configure_face_match_blueprint",
]
