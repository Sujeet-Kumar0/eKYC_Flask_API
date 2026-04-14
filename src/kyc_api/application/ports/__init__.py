"""Port interfaces - abstractions for external dependencies."""

from kyc_api.application.ports.address_lookup_port import (
    AddressDetails,
    AddressLookupPort,
    AddressLookupResult,
)
from kyc_api.application.ports.classification_port import (
    ClassificationPort,
    ClassificationResult,
    DocumentType,
)
from kyc_api.application.ports.face_matching_port import (
    FaceMatchingBackend,
    FaceMatchingPort,
    FaceMatchingResult,
)
from kyc_api.application.ports.object_detection_port import (
    BoundingBox,
    DetectionResult,
    ObjectDetectionPort,
)
from kyc_api.application.ports.ocr_port import (
    OCRPort,
    OCRResult,
)
from kyc_api.application.ports.segmentation_port import (
    SegmentationPort,
    SegmentationResult,
)

__all__ = [
    # Address Lookup
    "AddressDetails",
    "AddressLookupPort",
    "AddressLookupResult",
    # Classification
    "ClassificationPort",
    "ClassificationResult",
    "DocumentType",
    # Face Matching
    "FaceMatchingBackend",
    "FaceMatchingPort",
    "FaceMatchingResult",
    # Object Detection
    "BoundingBox",
    "DetectionResult",
    "ObjectDetectionPort",
    # OCR
    "OCRPort",
    "OCRResult",
    # Segmentation
    "SegmentationPort",
    "SegmentationResult",
]
