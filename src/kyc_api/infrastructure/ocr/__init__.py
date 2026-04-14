"""OCR infrastructure module.

Provides text extraction services and OCR adapter implementations.

Requirements: 4.7, 5.1, 5.3, 5.6 - Singleton text extractor service and adapters.
"""

from kyc_api.infrastructure.ocr.gcp_vision_adapter import GCPVisionAdapter
from kyc_api.infrastructure.ocr.text_extractor import (
    TextExtractorService,
    get_text_extractor_service,
)

__all__ = [
    "GCPVisionAdapter",
    "TextExtractorService",
    "get_text_extractor_service",
]
