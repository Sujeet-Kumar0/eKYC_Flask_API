"""Aadhaar front extraction use case.

Requirements: 4.1, 4.2 - Application layer use case orchestration.
Requirements: 5.1, 5.3 - Use generated models from openapi_models.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from openapi_models import AadhaarFrontData, AadhaarFrontResponse, ImageRequest

from kyc_api.application.ports.classification_port import ClassificationPort
from kyc_api.application.ports.object_detection_port import ObjectDetectionPort
from kyc_api.application.ports.ocr_port import OCRPort
from kyc_api.application.ports.segmentation_port import SegmentationPort
from kyc_api.application.utils import load_image_bytes
from kyc_api.domain.validators.aadhaar_validator import AadhaarValidator

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


# Field labels from YOLO model
class AadhaarFrontLabels:
    """YOLO detection labels for Aadhaar front."""
    
    NAME = 0
    DOB = 1
    GENDER = 2
    AADHAAR_NUMBER = 3
    PHOTO = 4
    VID = 5
    ISSUE_DATE = 6


@dataclass
class ExtractAadhaarFrontResult:
    """Result from Aadhaar front extraction."""
    
    response: AadhaarFrontResponse
    raw_text: str = ""
    classification_confidence: float = 0.0
    segmentation_confidence: float = 0.0


class ExtractAadhaarFrontUseCase:
    """Use case for extracting data from Aadhaar front side.
    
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
    
    def execute(self, request: ImageRequest) -> ExtractAadhaarFrontResult:
        """Execute Aadhaar front extraction.
        
        Args:
            request: ImageRequest with image data (base64 or URL)
            
        Returns:
            ExtractAadhaarFrontResult with extracted data
        """
        logger.info("Starting Aadhaar front extraction")
        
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
                image_bytes, target_class=0  # Aadhaar front class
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
            "Aadhaar front extraction complete",
            extra={
                "status": response.status,
                "confidence": response.data.confidence if response.data else 0.0,
            },
        )
        
        return ExtractAadhaarFrontResult(
            response=response,
            raw_text=raw_text,
            classification_confidence=classification_confidence,
            segmentation_confidence=segmentation_confidence,
        )
    
    def _parse_fields(
        self,
        detections: list,
        raw_text: str,
    ) -> AadhaarFrontResponse:
        """Parse extracted fields from detections and OCR text.
        
        Args:
            detections: YOLO detection results
            raw_text: OCR extracted text
            
        Returns:
            AadhaarFrontResponse with parsed fields
        """
        # Parse Aadhaar number from text
        aadhaar_number = None
        aadhaar_confidence = 0.0
        aadhaar_match = self._extract_aadhaar_number(raw_text)
        if aadhaar_match:
            aadhaar_text, aadhaar_confidence = aadhaar_match
            # Mask the Aadhaar number for the response
            aadhaar_number = AadhaarValidator.mask_number(aadhaar_text)
        
        # Parse name from text
        name = self._extract_name(raw_text)
        
        # Parse DOB from text
        dob = self._extract_dob(raw_text)
        
        # Parse gender from text
        gender = self._extract_gender(raw_text)
        
        # Calculate overall confidence
        confidences = []
        if aadhaar_confidence > 0:
            confidences.append(aadhaar_confidence)
        if name:
            confidences.append(0.8)  # Default confidence for name
        if dob:
            confidences.append(0.8)  # Default confidence for DOB
        
        overall_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        # Create the data object using generated model
        data = AadhaarFrontData(
            aadhaar_number=aadhaar_number,
            name=name,
            date_of_birth=dob,
            gender=gender,
            confidence=overall_confidence,
        )
        
        # Create the response using generated model
        response = AadhaarFrontResponse(
            status=0,  # 0 for success
            message="Success",
            data=data,
        )
        
        return response
    
    def _extract_aadhaar_number(self, text: str) -> Optional[tuple[str, float]]:
        """Extract Aadhaar number from OCR text.
        
        Args:
            text: OCR extracted text
            
        Returns:
            Tuple of (aadhaar_number, confidence) or None
        """
        # Pattern: 12 digits, possibly with spaces
        pattern = r'\b(\d{4}\s?\d{4}\s?\d{4})\b'
        matches = re.findall(pattern, text)
        
        for match in matches:
            # Clean and validate
            clean = match.replace(" ", "")
            if len(clean) == 12 and AadhaarValidator.is_valid_number(clean):
                return (clean, 0.9)
        
        # Try without validation for partial matches
        for match in matches:
            clean = match.replace(" ", "")
            if len(clean) == 12:
                return (clean, 0.7)
        
        return None
    
    def _extract_name(self, text: str) -> Optional[str]:
        """Extract name from OCR text.
        
        Args:
            text: OCR extracted text
            
        Returns:
            Extracted name or None
        """
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            # Look for name indicators
            if 'name' in line.lower() or 'नाम' in line:
                # Name is usually on the next line or after colon
                if ':' in line:
                    name = line.split(':', 1)[1].strip()
                    if name:
                        return name
                elif i + 1 < len(lines):
                    return lines[i + 1].strip()
        
        return None
    
    def _extract_dob(self, text: str) -> Optional[str]:
        """Extract date of birth from OCR text.
        
        Args:
            text: OCR extracted text
            
        Returns:
            Extracted DOB or None
        """
        # Pattern: DD/MM/YYYY or DD-MM-YYYY
        pattern = r'\b(\d{2}[/-]\d{2}[/-]\d{4})\b'
        match = re.search(pattern, text)
        
        if match:
            return match.group(1)
        
        # Try Year of Birth pattern
        yob_pattern = r'(?:YOB|Year of Birth)[:\s]*(\d{4})'
        yob_match = re.search(yob_pattern, text, re.IGNORECASE)
        
        if yob_match:
            return yob_match.group(1)
        
        return None
    
    def _extract_gender(self, text: str) -> Optional[str]:
        """Extract gender from OCR text.
        
        Args:
            text: OCR extracted text
            
        Returns:
            Extracted gender or None (Male, Female, or Other per OpenAPI spec)
        """
        text_lower = text.lower()
        
        if 'male' in text_lower and 'female' not in text_lower:
            return "Male"
        elif 'female' in text_lower:
            return "Female"
        elif 'पुरुष' in text:
            return "Male"
        elif 'महिला' in text or 'स्त्री' in text:
            return "Female"
        
        return None
    
    def _extract_vid(self, text: str) -> Optional[str]:
        """Extract VID from OCR text.
        
        Args:
            text: OCR extracted text
            
        Returns:
            Extracted VID or None
        """
        # VID pattern: 16 digits
        pattern = r'\b(\d{4}\s?\d{4}\s?\d{4}\s?\d{4})\b'
        matches = re.findall(pattern, text)
        
        for match in matches:
            clean = match.replace(" ", "")
            if len(clean) == 16:
                return clean
        
        return None
