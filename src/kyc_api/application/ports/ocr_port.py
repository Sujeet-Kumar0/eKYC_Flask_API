"""OCR port interface for text extraction.

Requirements: 4.1, 4.2, 5.4 - Port interfaces for external dependencies.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True, slots=True)
class OCRResult:
    """Result from OCR text extraction."""

    text: str
    confidence: float
    language: Optional[str] = None


class OCRPort(ABC):
    """Port interface for OCR text extraction services.

    Implementations:
    - GCPVisionAdapter (Google Cloud Vision)
    - Other OCR services
    """

    @abstractmethod
    def extract_text(self, image: bytes) -> OCRResult:
        """Extract text from an image.

        Args:
            image: Image bytes (PNG, JPEG, etc.)

        Returns:
            OCRResult with extracted text and confidence.

        Raises:
            OCRError: If text extraction fails.
        """
        pass

    @abstractmethod
    def extract_text_with_positions(
        self, image: bytes
    ) -> tuple[OCRResult, list[dict]]:
        """Extract text with bounding box positions.

        Args:
            image: Image bytes.

        Returns:
            Tuple of (OCRResult, list of word positions with bounding boxes).
        """
        pass
