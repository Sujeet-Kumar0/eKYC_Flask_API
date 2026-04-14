"""Aadhaar OCR blueprint.

Provides endpoints for Aadhaar card extraction and masking.

Requirements: 4.6 - API endpoints for Aadhaar processing.
Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
"""

from __future__ import annotations

from typing import Any, Optional

from flask import Blueprint, Response, jsonify, request

from openapi_models import ImageRequest

from kyc_api.app.flask.middleware.schema_validation import (
    ValidationError,
    validate_image_request,
)
from kyc_api.application.use_cases import (
    ExtractAadhaarBackUseCase,
    ExtractAadhaarFrontUseCase,
    MaskAadhaarUseCase,
)
from kyc_api.application.utils import ImageLoadError
from kyc_api.infrastructure.logging.structured_logger import get_logger

logger = get_logger(__name__)

# Create blueprint
aadhaar_bp = Blueprint("aadhaar", __name__)

# Use case instances (will be injected via configure)
_aadhaar_front_use_case: Optional[ExtractAadhaarFrontUseCase] = None
_aadhaar_back_use_case: Optional[ExtractAadhaarBackUseCase] = None
_mask_aadhaar_use_case: Optional[MaskAadhaarUseCase] = None


def configure_aadhaar_blueprint(
    aadhaar_front_use_case: ExtractAadhaarFrontUseCase,
    aadhaar_back_use_case: ExtractAadhaarBackUseCase,
    mask_aadhaar_use_case: MaskAadhaarUseCase,
) -> None:
    """Configure blueprint with use case instances.
    
    Args:
        aadhaar_front_use_case: Use case for front extraction
        aadhaar_back_use_case: Use case for back extraction
        mask_aadhaar_use_case: Use case for masking
    """
    global _aadhaar_front_use_case, _aadhaar_back_use_case, _mask_aadhaar_use_case
    _aadhaar_front_use_case = aadhaar_front_use_case
    _aadhaar_back_use_case = aadhaar_back_use_case
    _mask_aadhaar_use_case = mask_aadhaar_use_case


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


@aadhaar_bp.route("/aadhaarfrontextract", methods=["POST"])
@validate_image_request(image_field="image")
def extract_aadhaar_front() -> tuple[Response, int]:
    """Extract data from Aadhaar card front.
    
    Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
    
    Request body:
        {
            "image": "base64_encoded_image or URL"
        }
    
    Returns:
        JSON response with extracted Aadhaar front data
    """
    if _aadhaar_front_use_case is None:
        return jsonify({
            "status": -1,
            "message": "Service not configured",
        }), 503
    
    logger.info("Aadhaar front extraction requested")
    
    # Convert HTTP request directly to ImageRequest model
    image_request = _get_image_request_from_http()
    
    # Execute use case with generated model
    try:
        result = _aadhaar_front_use_case.execute(image_request)
    except ImageLoadError as e:
        logger.warning(f"Image load failed: {e.message}")
        return jsonify({
            "status": -1,
            "message": e.message,
        }), 400
    
    logger.info(
        "Aadhaar front extraction completed",
        extra={"extra": {"status": result.response.status}}
    )
    
    return jsonify(result.response.to_dict()), 200


@aadhaar_bp.route("/aadhaarbackextract", methods=["POST"])
@validate_image_request(image_field="image")
def extract_aadhaar_back() -> tuple[Response, int]:
    """Extract data from Aadhaar card back.
    
    Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
    
    Request body:
        {
            "image": "base64_encoded_image or URL"
        }
    
    Returns:
        JSON response with extracted Aadhaar back data
    """
    if _aadhaar_back_use_case is None:
        return jsonify({
            "status": -1,
            "message": "Service not configured",
        }), 503
    
    logger.info("Aadhaar back extraction requested")
    
    # Convert HTTP request directly to ImageRequest model
    image_request = _get_image_request_from_http()
    
    # Execute use case with generated model
    try:
        result = _aadhaar_back_use_case.execute(image_request)
    except ImageLoadError as e:
        logger.warning(f"Image load failed: {e.message}")
        return jsonify({
            "status": -1,
            "message": e.message,
        }), 400
    
    logger.info(
        "Aadhaar back extraction completed",
        extra={"extra": {"status": result.response.status}}
    )
    
    return jsonify(result.response.to_dict()), 200


@aadhaar_bp.route("/aadhaarmasking", methods=["POST"])
@validate_image_request(image_field="image")
def mask_aadhaar() -> tuple[Response, int]:
    """Mask Aadhaar number in image.
    
    Requirements: 5.6 - Convert HTTP requests directly to generated model instances.
    
    Request body:
        {
            "image": "base64_encoded_image or URL"
        }
    
    Returns:
        JSON response with masked image
    """
    if _mask_aadhaar_use_case is None:
        return jsonify({
            "status": -1,
            "message": "Service not configured",
        }), 503
    
    logger.info("Aadhaar masking requested")
    
    # Convert HTTP request directly to ImageRequest model
    image_request = _get_image_request_from_http()
    
    # Execute use case with generated model
    try:
        result = _mask_aadhaar_use_case.execute(image_request)
    except ImageLoadError as e:
        logger.warning(f"Image load failed: {e.message}")
        return jsonify({
            "status": -1,
            "message": e.message,
        }), 400
    
    logger.info(
        "Aadhaar masking completed",
        extra={"extra": {"status": result.response.status}}
    )
    
    return jsonify(result.response.to_dict()), 200
