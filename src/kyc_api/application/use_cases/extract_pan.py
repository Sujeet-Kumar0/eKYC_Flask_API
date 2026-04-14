"""PAN extraction use case.

Requirements: 4.1, 4.2 - Application layer use case orchestration.
Requirements: 5.1, 5.3 - Use generated models from openapi_models.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from openapi_models import ImageRequest, PANData, PANResponse

from kyc_api.application.ports.classification_port import ClassificationPort
from kyc_api.application.ports.object_detection_port import ObjectDetectionPort
from kyc_api.application.ports.ocr_port import OCRPort
from kyc_api.application.ports.segmentation_port import SegmentationPort
from kyc_api.application.utils import load_image_bytes
from kyc_api.domain.validators.pan_validator import PANValidator

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


# Field labels from YOLO model
class PANLabels:
    """YOLO detection labels for PAN card."""
    
    PAN_NUMBER = 0
    NAME = 1
    FATHER_NAME = 2
    DOB = 3
    PHOTO = 4
    SIGNATURE = 5


@dataclass
class ExtractPANResult:
    """Result from PAN extraction."""
    
    response: PANResponse
    raw_text: str = ""
    classification_confidence: float = 0.0
    segmentation_confidence: float = 0.0


class ExtractPANUseCase:
    """Use case for extracting data from PAN card.
    
    Requirements: 4.1, 4.2 - Application layer orchestration.
    Requirements: 5.1, 5.3 - Use generated models from openapi_models.
    
    This use case orchestrates:
    1. Document classification (optional)
    2. Document segmentation (optional)
    3. Object detection (YOLO)
    4. OCR text extraction
    5. Field parsing and validation
    """
    
    def __init__(
        self,
        classifier: Optional[ClassificationPort] = None,
        segmenter: Optional[SegmentationPort] = None,
        detector: ObjectDetectionPort = None,
        ocr: OCRPort = None,
        enable_classification: bool = True,
        enable_segmentation: bool = True,
    ):
        """Initialize use case with required ports.
        
        Args:
            classifier: Document classification port (optional)
            segmenter: Document segmentation port (optional)
            detector: Object detection port (required)
            ocr: OCR text extraction port (required)
            enable_classification: Whether to run classification step
            enable_segmentation: Whether to run segmentation step
        """
        self._classifier = classifier
        self._segmenter = segmenter
        self._detector = detector
        self._ocr = ocr
        self._enable_classification = enable_classification
        self._enable_segmentation = enable_segmentation
    
    def execute(self, request: ImageRequest) -> ExtractPANResult:
        """Execute PAN extraction.
        
        Args:
            request: ImageRequest with image data (base64 or URL)
            
        Returns:
            ExtractPANResult with extracted data
        """
        logger.info("Starting PAN extraction")
        
        # Load image bytes from request
        image_bytes = load_image_bytes(request.image)
        
        classification_confidence = 0.0
        segmentation_confidence = 0.0
        
        # Step 1: Classification (optional)
        if self._enable_classification and self._classifier:
            class_id, classification_confidence = self._classifier.classify(image_bytes)
            logger.debug(f"Classification: class={class_id}, conf={classification_confidence:.3f}")
        
        # Step 2: Segmentation (optional)
        if self._enable_segmentation and self._segmenter:
            image_bytes, segmentation_confidence = self._segmenter.segment(
                image_bytes, target_class=2  # PAN class
            )
            logger.debug(f"Segmentation: conf={segmentation_confidence:.3f}")
        
        # Step 3: Object detection
        detections = self._detector.detect(image_bytes)
        logger.debug(f"Detection: {len(detections)} objects found")
        
        # Step 4: OCR text extraction
        raw_text = self._ocr.extract_text(image_bytes)
        logger.debug(f"OCR: {len(raw_text)} characters extracted")
        
        # Step 5: Parse fields from detections and OCR
        response = self._parse_fields(detections, raw_text)
        
        logger.info(
            "PAN extraction complete",
            extra={
                "status": response.status,
                "confidence": response.data.confidence if response.data else 0.0,
            },
        )
        
        return ExtractPANResult(
            response=response,
            raw_text=raw_text,
            classification_confidence=classification_confidence,
            segmentation_confidence=segmentation_confidence,
        )
    
    def _parse_fields(
        self,
        detections: list,
        raw_text: str,
    ) -> PANResponse:
        """Parse extracted fields from detections and OCR text.
        
        Args:
            detections: YOLO detection results
            raw_text: OCR extracted text
            
        Returns:
            PANResponse with parsed fields
        """
        # Parse PAN number from text
        pan_number = None
        pan_confidence = 0.0
        pan_match = self._extract_pan_number(raw_text)
        if pan_match:
            pan_number, pan_confidence = pan_match
        
        # Parse name from text
        name = self._extract_name(raw_text)
        
        # Parse father's name from text
        father_name = self._extract_father_name(raw_text)
        
        # Parse DOB from text
        dob = self._extract_dob(raw_text)
        
        # Calculate overall confidence
        confidences = []
        if pan_confidence > 0:
            confidences.append(pan_confidence)
        if name:
            confidences.append(0.8)  # Default confidence for name
        if dob:
            confidences.append(0.8)  # Default confidence for DOB
        
        overall_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        # Create the data object using generated model
        data = PANData(
            pan_number=pan_number,
            name=name,
            father_name=father_name,
            date_of_birth=dob,
            confidence=overall_confidence,
        )
        
        # Create the response using generated model
        response = PANResponse(
            status=0,  # 0 for success
            message="Success",
            data=data,
        )
        
        return response
    
    def _extract_pan_number(self, text: str) -> Optional[tuple[str, float]]:
        """Extract PAN number from OCR text.
        
        PAN format: AAAAA9999A (5 letters, 4 digits, 1 letter)
        """
        # PAN pattern
        pattern = r'\b([A-Z]{5}[0-9]{4}[A-Z])\b'
        matches = re.findall(pattern, text.upper())
        
        for match in matches:
            if PANValidator.is_valid_number(match):
                return (match, 0.9)
        
        # Return first match even if validation fails
        if matches:
            return (matches[0], 0.7)
        
        return None
    
    def _extract_name(self, text: str) -> Optional[str]:
        """Extract name from OCR text."""
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            line_lower = line.lower()
            
            # Look for name indicators
            if 'name' in line_lower and 'father' not in line_lower:
                # Name is usually on the next line or after colon
                if ':' in line:
                    name = line.split(':', 1)[1].strip()
                    if name and len(name) > 2:
                        return name.upper()
                elif i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if next_line and len(next_line) > 2:
                        return next_line.upper()
        
        return None
    
    def _extract_father_name(self, text: str) -> Optional[str]:
        """Extract father's name from OCR text."""
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            line_lower = line.lower()
            
            # Look for father's name indicators
            if "father" in line_lower or "पिता" in line:
                if ':' in line:
                    name = line.split(':', 1)[1].strip()
                    if name and len(name) > 2:
                        return name.upper()
                elif i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if next_line and len(next_line) > 2:
                        return next_line.upper()
        
        return None
    
    def _extract_dob(self, text: str) -> Optional[str]:
        """Extract date of birth from OCR text."""
        # Pattern: DD/MM/YYYY or DD-MM-YYYY
        pattern = r'\b(\d{2}[/-]\d{2}[/-]\d{4})\b'
        match = re.search(pattern, text)
        
        if match:
            return match.group(1)
        
        return None
