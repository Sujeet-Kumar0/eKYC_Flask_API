"""Aadhaar back extraction use case.

Requirements: 4.1, 4.2 - Application layer use case orchestration.
Requirements: 5.1, 5.3 - Use generated models from openapi_models.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from openapi_models import AadhaarBackData, AadhaarBackResponse, Address, ImageRequest

from kyc_api.application.ports.address_lookup_port import AddressLookupPort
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
class AadhaarBackLabels:
    """YOLO detection labels for Aadhaar back."""
    
    ADDRESS = 0
    AADHAAR_NUMBER = 1
    VID = 2
    QR_CODE = 3


@dataclass
class ExtractAadhaarBackResult:
    """Result from Aadhaar back extraction."""
    
    response: AadhaarBackResponse
    raw_text: str = ""
    classification_confidence: float = 0.0
    segmentation_confidence: float = 0.0


class ExtractAadhaarBackUseCase:
    """Use case for extracting data from Aadhaar back side.
    
    Requirements: 4.1, 4.2 - Application layer orchestration.
    Requirements: 5.1, 5.3 - Use generated models from openapi_models.
    
    This use case orchestrates:
    1. Document classification (optional)
    2. Document segmentation (optional)
    3. Object detection (YOLO)
    4. OCR text extraction
    5. Address parsing with pincode lookup
    """
    
    def __init__(
        self,
        classifier: Optional[ClassificationPort] = None,
        segmenter: Optional[SegmentationPort] = None,
        detector: ObjectDetectionPort = None,
        ocr: OCRPort = None,
        address_lookup: Optional[AddressLookupPort] = None,
        enable_classification: bool = True,
        enable_segmentation: bool = True,
    ):
        """Initialize use case with required ports.
        
        Args:
            classifier: Document classification port (optional)
            segmenter: Document segmentation port (optional)
            detector: Object detection port (required)
            ocr: OCR text extraction port (required)
            address_lookup: Address lookup port for pincode (optional)
            enable_classification: Whether to run classification step
            enable_segmentation: Whether to run segmentation step
        """
        self._classifier = classifier
        self._segmenter = segmenter
        self._detector = detector
        self._ocr = ocr
        self._address_lookup = address_lookup
        self._enable_classification = enable_classification
        self._enable_segmentation = enable_segmentation
    
    def execute(self, request: ImageRequest) -> ExtractAadhaarBackResult:
        """Execute Aadhaar back extraction.
        
        Args:
            request: ImageRequest with image data (base64 or URL)
            
        Returns:
            ExtractAadhaarBackResult with extracted data
        """
        logger.info("Starting Aadhaar back extraction")
        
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
                image_bytes, target_class=1  # Aadhaar back class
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
            "Aadhaar back extraction complete",
            extra={
                "status": response.status,
                "confidence": response.data.confidence if response.data else 0.0,
            },
        )
        
        return ExtractAadhaarBackResult(
            response=response,
            raw_text=raw_text,
            classification_confidence=classification_confidence,
            segmentation_confidence=segmentation_confidence,
        )
    
    def _parse_fields(
        self,
        detections: list,
        raw_text: str,
    ) -> AadhaarBackResponse:
        """Parse extracted fields from detections and OCR text.
        
        Args:
            detections: YOLO detection results
            raw_text: OCR extracted text
            
        Returns:
            AadhaarBackResponse with parsed fields
        """
        # Parse address from text
        address = self._extract_address(raw_text)
        
        # Calculate overall confidence
        confidence = 0.0
        if address:
            confidence = 0.8  # Default confidence for address extraction
        
        # Create the data object using generated model
        data = AadhaarBackData(
            address=address,
            confidence=confidence,
        )
        
        # Create the response using generated model
        response = AadhaarBackResponse(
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
        pattern = r'\b(\d{4}\s?\d{4}\s?\d{4})\b'
        matches = re.findall(pattern, text)
        
        for match in matches:
            clean = match.replace(" ", "")
            if len(clean) == 12 and AadhaarValidator.is_valid_number(clean):
                return (clean, 0.9)
        
        for match in matches:
            clean = match.replace(" ", "")
            if len(clean) == 12:
                return (clean, 0.7)
        
        return None
    
    def _extract_address(self, text: str) -> Optional[Address]:
        """Extract and parse address from OCR text.
        
        Args:
            text: OCR extracted text
            
        Returns:
            Address model with parsed components or None
        """
        # Find address section
        address_text = self._find_address_section(text)
        if not address_text:
            return None
        
        # Parse address components
        components = self._parse_address_components(address_text)
        
        # Lookup pincode details if available
        if components.get("pincode") and self._address_lookup:
            try:
                lookup_result = self._address_lookup.lookup_by_pincode(components["pincode"])
                if lookup_result:
                    # Enrich with lookup data
                    if not components.get("state"):
                        components["state"] = lookup_result.state
                    if not components.get("district"):
                        components["district"] = lookup_result.district
            except Exception as e:
                logger.warning(f"Address lookup failed: {e}")
        
        return Address(
            full_address=address_text,
            house_number=components.get("house_number"),
            street=components.get("street"),
            landmark=components.get("landmark"),
            locality=components.get("locality"),
            district=components.get("district"),
            state=components.get("state"),
            pincode=components.get("pincode"),
        )
    
    def _find_address_section(self, text: str) -> Optional[str]:
        """Find the address section in OCR text.
        
        Args:
            text: OCR extracted text
            
        Returns:
            Address text or None
        """
        lines = text.split('\n')
        address_lines = []
        in_address = False
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Start of address section
            if 'address' in line.lower() or 'पता' in line:
                in_address = True
                # Check if address is on same line after colon
                if ':' in line:
                    addr_part = line.split(':', 1)[1].strip()
                    if addr_part:
                        address_lines.append(addr_part)
                continue
            
            # End markers
            if in_address:
                # Stop at VID or other sections
                if any(marker in line.lower() for marker in ['vid', 'virtual', 'aadhaar']):
                    if re.search(r'\d{16}', line):  # VID
                        break
                    if re.search(r'\d{4}\s?\d{4}\s?\d{4}', line):  # Aadhaar
                        break
                
                address_lines.append(line)
        
        if address_lines:
            return ' '.join(address_lines)
        
        return None
    
    def _parse_address_components(self, address_text: str) -> dict[str, Optional[str]]:
        """Parse address into components.
        
        Args:
            address_text: Full address text
            
        Returns:
            Dictionary with address components
        """
        components: dict[str, Optional[str]] = {
            "house_number": None,
            "street": None,
            "landmark": None,
            "locality": None,
            "district": None,
            "state": None,
            "pincode": None,
        }
        
        # Extract pincode (6 digits)
        pincode_match = re.search(r'\b(\d{6})\b', address_text)
        if pincode_match:
            components["pincode"] = pincode_match.group(1)
        
        # Extract state
        states = [
            'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar',
            'Chhattisgarh', 'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh',
            'Jharkhand', 'Karnataka', 'Kerala', 'Madhya Pradesh', 'Maharashtra',
            'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Odisha', 'Punjab',
            'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura',
            'Uttar Pradesh', 'Uttarakhand', 'West Bengal', 'Delhi',
        ]
        for state in states:
            if state.lower() in address_text.lower():
                components["state"] = state
                break
        
        # Extract district
        district_match = re.search(
            r'(?:District|Dist)[:\s]*([^,\n]+)',
            address_text,
            re.IGNORECASE,
        )
        if district_match:
            components["district"] = district_match.group(1).strip()
        
        return components
    
    def _extract_vid(self, text: str) -> Optional[str]:
        """Extract VID from OCR text.
        
        Args:
            text: OCR extracted text
            
        Returns:
            Extracted VID or None
        """
        pattern = r'\b(\d{4}\s?\d{4}\s?\d{4}\s?\d{4})\b'
        matches = re.findall(pattern, text)
        
        for match in matches:
            clean = match.replace(" ", "")
            if len(clean) == 16:
                return clean
        
        return None
