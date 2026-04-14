"""Face matching blueprint.

Provides endpoints for face comparison.

Requirements: 4.6 - API endpoints for face matching.
Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
"""

from __future__ import annotations

from typing import Optional

from flask import Blueprint, Response, jsonify, request

from openapi_models import FaceMatchRequest, ManualFaceMatchRequest

from kyc_api.app.flask.middleware.schema_validation import (
    ValidationError,
    validate_json_request,
)
from kyc_api.application.use_cases import MatchFacesUseCase
from kyc_api.application.utils import ImageLoadError
from kyc_api.infrastructure.logging.structured_logger import get_logger

logger = get_logger(__name__)

# Create blueprint
face_match_bp = Blueprint("face_match", __name__)

# Use case instance (will be injected via configure)
_face_match_use_case: Optional[MatchFacesUseCase] = None


def configure_face_match_blueprint(face_match_use_case: MatchFacesUseCase) -> None:
    """Configure blueprint with use case instance.
    
    Args:
        face_match_use_case: Use case for face matching
    """
    global _face_match_use_case
    _face_match_use_case = face_match_use_case


def _get_face_match_request_from_http() -> FaceMatchRequest:
    """Convert HTTP request directly to FaceMatchRequest model.
    
    Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
    
    Returns:
        FaceMatchRequest instance from openapi_models
        
    Raises:
        ValidationError: If images not provided
    """
    data = request.get_json(force=True)
    if not data:
        raise ValidationError(message="Request body is empty")
    
    # Check for image fields (support various naming conventions)
    image1 = (
        data.get("image1") or 
        data.get("Image1") or 
        data.get("sourceImage") or
        data.get("aadhaarImage")
    )
    image2 = (
        data.get("image2") or 
        data.get("Image2") or 
        data.get("targetImage") or
        data.get("selfieImage")
    )
    
    if not image1:
        raise ValidationError(
            message="Missing required field: image1 (or sourceImage/aadhaarImage)",
            field="image1",
        )
    
    if not image2:
        raise ValidationError(
            message="Missing required field: image2 (or targetImage/selfieImage)",
            field="image2",
        )
    
    # Create FaceMatchRequest directly from HTTP request data
    return FaceMatchRequest(image1=image1, image2=image2)


@face_match_bp.route("/aadhaarfacematch", methods=["POST"])
@validate_json_request(required_fields=["image1", "image2"])
def aadhaar_face_match() -> tuple[Response, int]:
    """Compare faces from Aadhaar and selfie images.
    
    Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
    
    Request body:
        {
            "image1": "base64_encoded_aadhaar_image or URL",
            "image2": "base64_encoded_selfie_image or URL"
        }
    
    Returns:
        JSON response with face match result
    """
    if _face_match_use_case is None:
        return jsonify({
            "status": -1,
            "message": "Service not configured",
        }), 503
    
    logger.info("Aadhaar face match requested")
    
    # Convert HTTP request directly to FaceMatchRequest model
    face_match_request = _get_face_match_request_from_http()
    
    # Execute use case with generated model
    try:
        result = _face_match_use_case.execute(face_match_request)
    except ImageLoadError as e:
        logger.warning(f"Image load failed: {e.message}")
        return jsonify({
            "status": -1,
            "message": e.message,
        }), 400
    
    logger.info(
        "Aadhaar face match completed",
        extra={"extra": {"status": result.response.status, "match": result.response.data.is_match if result.response.data else False}}
    )
    
    return jsonify(result.response.to_dict()), 200

@face_match_bp.route("/manual/aadhaarFaceMatch", methods=["POST"])
def manual_aadhaar_face_match() -> tuple[Response, int]:
    """Manual face matching endpoint with additional options.
    
    Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
    
    Request body:
        {
            "sourceImage": "base64_encoded_source_image or URL",
            "targetImage": "base64_encoded_target_image or URL",
            "threshold": 0.6  // optional, default 0.6
        }
    
    Returns:
        JSON response with face match result
    """
    if _face_match_use_case is None:
        return jsonify({
            "status": -1,
            "message": "Service not configured",
        }), 503
    
    logger.info("Manual Aadhaar face match requested")
    
    data = request.get_json(force=True)
    if not data:
        raise ValidationError(message="Request body is empty")
    
    source_image = data.get("sourceImage")
    target_image = data.get("targetImage")
    threshold = data.get("threshold", 0.6)
    
    if not source_image:
        raise ValidationError(
            message="Missing required field: sourceImage",
            field="sourceImage",
        )
    
    if not target_image:
        raise ValidationError(
            message="Missing required field: targetImage",
            field="targetImage",
        )
    
    # Validate threshold
    try:
        threshold = float(threshold)
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Threshold must be between 0 and 1")
    except (TypeError, ValueError) as e:
        raise ValidationError(
            message=f"Invalid threshold: {e}",
            field="threshold",
        )
    
    # Create ManualFaceMatchRequest directly from HTTP request data
    # Note: ManualFaceMatchRequest uses sourceImage/targetImage field names
    manual_request = ManualFaceMatchRequest(
        source_image=source_image,
        target_image=target_image,
        threshold=threshold,
    )
    
    # Convert to FaceMatchRequest for use case (use case expects image1/image2)
    face_match_request = FaceMatchRequest(
        image1=manual_request.source_image,
        image2=manual_request.target_image,
    )
    
    # Execute use case with generated model
    try:
        result = _face_match_use_case.execute(face_match_request)
    except ImageLoadError as e:
        logger.warning(f"Image load failed: {e.message}")
        return jsonify({
            "status": -1,
            "message": e.message,
        }), 400
    
    logger.info(
        "Manual Aadhaar face match completed",
        extra={
            "extra": {
                "status": result.response.status,
                "match": result.response.data.is_match if result.response.data else False,
                "threshold": threshold,
            }
        }
    )
    
    return jsonify(result.response.to_dict()), 200
