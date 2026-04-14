"""Face matching result entity.

Requirements: 4.1 - Domain layer entities.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from kyc_api.domain.value_objects.confidence import Confidence


class FaceMatchSource(Enum):
    """Source of face matching result."""

    DEEPFACE = "deepface"
    AWS_REKOGNITION = "aws_rekognition"
    UNKNOWN = "unknown"


@dataclass(slots=True)
class FaceMatchResult:
    """Entity representing face matching result."""

    is_match: bool
    similarity: Confidence
    source: FaceMatchSource = FaceMatchSource.UNKNOWN
    face1_detected: bool = True
    face2_detected: bool = True
    error_message: Optional[str] = None

    @property
    def is_successful(self) -> bool:
        """Check if face matching completed successfully."""
        return self.face1_detected and self.face2_detected and self.error_message is None

    def to_dict(self) -> dict:
        """Convert entity to dictionary for API response."""
        return {
            "isMatch": self.is_match,
            "similarity": self.similarity.value,
            "similarityPercentage": self.similarity.percentage,
            "source": self.source.value,
            "face1Detected": self.face1_detected,
            "face2Detected": self.face2_detected,
            "successful": self.is_successful,
        }

    @classmethod
    def create_match(
        cls,
        similarity: float,
        source: FaceMatchSource,
        threshold: float = 0.6,
    ) -> "FaceMatchResult":
        """Create a successful face match result."""
        conf = Confidence(similarity)
        return cls(
            is_match=similarity >= threshold,
            similarity=conf,
            source=source,
        )

    @classmethod
    def create_error(cls, error_message: str) -> "FaceMatchResult":
        """Create an error face match result."""
        return cls(
            is_match=False,
            similarity=Confidence(0.0),
            error_message=error_message,
            face1_detected=False,
            face2_detected=False,
        )
