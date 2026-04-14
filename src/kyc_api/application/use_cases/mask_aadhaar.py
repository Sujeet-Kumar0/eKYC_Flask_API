"""Aadhaar masking use case.

Requirements: 4.1, 4.2 - Application layer use case orchestration.
Requirements: 5.1, 5.3 - Use generated models from openapi_models.
"""

from __future__ import annotations

import base64
import io
import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from openapi_models import AadhaarMaskingResponse, AadhaarMaskingResponseData, ImageRequest

from kyc_api.application.ports.object_detection_port import ObjectDetectionPort
from kyc_api.application.ports.ocr_port import OCRPort
from kyc_api.application.utils import load_image_bytes

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


@dataclass
class MaskAadhaarResult:
    """Result from Aadhaar masking."""
    
    response: AadhaarMaskingResponse
    original_number: Optional[str] = None
    masked_number: Optional[str] = None


class MaskAadhaarUseCase:
    """Use case for masking Aadhaar number in images.
    
    Requirements: 4.1, 4.2 - Application layer orchestration.
    Requirements: 5.1, 5.3 - Use generated models from openapi_models.
    
    This use case orchestrates:
    1. Object detection to find Aadhaar number location
    2. OCR to extract the number
    3. Image manipulation to mask the number
    """
    
    def __init__(
        self,
        detector: Optional[ObjectDetectionPort] = None,
        ocr: Optional[OCRPort] = None,
        default_mask_type: str = "full",
    ):
        """Initialize use case with ports.
        
        Args:
            detector: Object detection port for finding Aadhaar number
            ocr: OCR port for extracting number text
            default_mask_type: Default mask type ("full" or "partial")
        """
        self._detector = detector
        self._ocr = ocr
        self._default_mask_type = default_mask_type
    
    def execute(self, request: ImageRequest, mask_type: Optional[str] = None) -> MaskAadhaarResult:
        """Execute Aadhaar masking.
        
        Args:
            request: ImageRequest with image data (base64 or URL)
            mask_type: Optional mask type ("full" or "partial"), defaults to "full"
            
        Returns:
            MaskAadhaarResult with masked image response
        """
        mask_type = mask_type or self._default_mask_type
        
        logger.info("Starting Aadhaar masking")
        
        # Load image bytes from request
        image_bytes = load_image_bytes(request.image)
        
        # Find Aadhaar number regions
        aadhaar_regions = []
        
        if self._detector:
            # Use YOLO detection to find Aadhaar number regions
            detections = self._detector.detect(image_bytes)
            for detection in detections:
                # Label 3 is typically Aadhaar number
                if detection.label == 3:
                    aadhaar_regions.append({
                        "x1": detection.x1,
                        "y1": detection.y1,
                        "x2": detection.x2,
                        "y2": detection.y2,
                    })
        
        # Extract original number if OCR available
        original_number = None
        if self._ocr:
            raw_text = self._ocr.extract_text(image_bytes)
            original_number = self._extract_aadhaar_number(raw_text)
        
        # Mask the image
        masked_image_bytes = self._mask_regions(
            image_bytes,
            aadhaar_regions,
            mask_type=mask_type,
        )
        
        # Create masked number string
        masked_number = None
        if original_number:
            masked_number = self._create_masked_number(original_number, mask_type)
        
        logger.info(
            "Aadhaar masking complete",
            extra={
                "regions_masked": len(aadhaar_regions),
                "mask_type": mask_type,
            },
        )
        
        # Convert masked image bytes to base64 for response
        masked_image_base64 = base64.b64encode(masked_image_bytes).decode("utf-8")
        
        # Create the data object using generated model
        data = AadhaarMaskingResponseData(
            masked_image=masked_image_base64,
        )
        
        # Create the response using generated model
        response = AadhaarMaskingResponse(
            status=0,  # 0 for success
            message="Success",
            data=data,
        )
        
        return MaskAadhaarResult(
            response=response,
            original_number=original_number,
            masked_number=masked_number,
        )
    
    def _extract_aadhaar_number(self, text: str) -> Optional[str]:
        """Extract Aadhaar number from OCR text."""
        pattern = r'\b(\d{4}\s?\d{4}\s?\d{4})\b'
        matches = re.findall(pattern, text)
        
        for match in matches:
            clean = match.replace(" ", "")
            if len(clean) == 12:
                return clean
        
        return None
    
    def _create_masked_number(self, number: str, mask_type: str) -> str:
        """Create masked version of Aadhaar number.
        
        Args:
            number: Original 12-digit Aadhaar number
            mask_type: "full" or "partial"
            
        Returns:
            Masked number string
        """
        if mask_type == "full":
            return "XXXX XXXX XXXX"
        else:
            # Partial - show last 4 digits
            return f"XXXX XXXX {number[-4:]}"
    
    def _mask_regions(
        self,
        image_bytes: bytes,
        regions: list,
        mask_type: str = "full",
    ) -> bytes:
        """Mask specified regions in the image.
        
        Args:
            image_bytes: Original image bytes
            regions: List of regions to mask (x1, y1, x2, y2)
            mask_type: "full" or "partial"
            
        Returns:
            Masked image bytes
        """
        try:
            from PIL import Image, ImageDraw
            
            # Load image
            img = Image.open(io.BytesIO(image_bytes))
            draw = ImageDraw.Draw(img)
            
            for region in regions:
                x1, y1, x2, y2 = region["x1"], region["y1"], region["x2"], region["y2"]
                
                if mask_type == "full":
                    # Mask entire region with black rectangle
                    draw.rectangle([x1, y1, x2, y2], fill="black")
                else:
                    # Partial mask - only mask first 8 digits (2/3 of width)
                    width = x2 - x1
                    mask_width = int(width * 0.67)
                    draw.rectangle([x1, y1, x1 + mask_width, y2], fill="black")
            
            # Convert back to bytes
            output = io.BytesIO()
            img_format = img.format or "JPEG"
            img.save(output, format=img_format)
            return output.getvalue()
            
        except ImportError:
            logger.warning("PIL not available, returning original image")
            return image_bytes
        except Exception as e:
            logger.error(f"Image masking failed: {e}")
            return image_bytes
