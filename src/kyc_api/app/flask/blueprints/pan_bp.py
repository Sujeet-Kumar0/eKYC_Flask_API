"""PAN OCR blueprint.

Provides endpoints for PAN card extraction.

Requirements: 4.6 - API endpoints for PAN processing.
Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
"""

from __future__ import annotations

from typing import Optional

from flask import Blueprint, Response, jsonify, request

from openapi_models import ImageRequest

from kyc_api.app.flask.middleware.schema_validation import (
    ValidationError,
    validate_image_request,
)
from kyc_api.application.use_cases import ExtractPANUseCase
from kyc_api.application.utils import ImageLoadError
from kyc_api.infrastructure.logging.structured_logger import get_logger

logger = get_logger(__name__)

# Create blueprint
pan_bp = Blueprint("pan", __name__)

# Use case instance (will be injected via configure)
_pan_use_case: Optional[ExtractPANUseCase] = None


def configure_pan_blueprint(pan_use_case: ExtractPANUseCase) -> None:
    """Configure blueprint with use case instance.
    
    Args:
        pan_use_case: Use case for PAN extraction
    """
    global _pan_use_case
    _pan_use_case = pan_use_case


def _get_image_request_from_http() -> ImageRequest:
    """Convert HTTP request directly to ImageRequest model.
    
    Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
    
    Returns:
        ImageRequest instance from openapi_models
        
    Raises:
        ValidationError: If image not provided
    """
    data = request.get_json(force=True)
    if not data:
        raise ValidationError(message="Request body is empty")
    
    # Check for image field (support both 'image' and 'Image')
    image = data.get("image") or data.get("Image")
    if not image:
        raise ValidationError(
            message="Missing required field: image",
            field="image",
        )
    
    # Create ImageRequest directly from HTTP request data
    return ImageRequest(image=image)


@pan_bp.route("/panextract", methods=["POST"])
@validate_image_request(image_field="image")
def extract_pan() -> tuple[Response, int]:
    """Extract data from PAN card.
    
    Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
    
    Request body:
        {
            "image": "base64_encoded_image or URL"
        }
    
    Returns:
        JSON response with extracted PAN data
    """
    if _pan_use_case is None:
        return jsonify({
            "status": -1,
            "message": "Service not configured",
        }), 503
    
    logger.info("PAN extraction requested")
    
    # Convert HTTP request directly to ImageRequest model
    image_request = _get_image_request_from_http()
    
    # Execute use case with generated model
    try:
        result = _pan_use_case.execute(image_request)
    except ImageLoadError as e:
        logger.warning(f"Image load failed: {e.message}")
        return jsonify({
            "status": -1,
            "message": e.message,
        }), 400
    
    logger.info(
        "PAN extraction completed",
        extra={"extra": {"status": result.response.status}}
    )
    
    return jsonify(result.response.to_dict()), 200
