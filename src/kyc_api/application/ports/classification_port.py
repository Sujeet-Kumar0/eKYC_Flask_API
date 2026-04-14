"""Classification port interface for document classification.

Requirements: 4.1, 4.2, 5.4 - Port interfaces for ML models.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import IntEnum


class DocumentType(IntEnum):
    """Document type classification labels."""

    UNKNOWN = 0
    AADHAAR_FRONT = 1
    AADHAAR_BACK = 2
    PAN = 3
    PASSPORT_FRONT = 4
    PASSPORT_BACK = 5
    DRIVING_LICENSE = 6
    VOTER_ID = 7


@dataclass(frozen=True, slots=True)
class ClassificationResult:
    """Result from document classification."""

    document_type: DocumentType
    confidence: float
    inference_time_ms: float
    all_scores: dict[DocumentType, float] | None = None


class ClassificationPort(ABC):
    """Port interface for document classification.

    Classifies document images into types (Aadhaar, PAN, etc.).
    """

    @abstractmethod
    def classify(self, image: bytes) -> ClassificationResult:
        """Classify a document image.

        Args:
            image: Image bytes.

        Returns:
            ClassificationResult with document type and confidence.
        """
        pass

    @abstractmethod
    def get_supported_types(self) -> list[DocumentType]:
        """Get list of supported document types."""
        pass
