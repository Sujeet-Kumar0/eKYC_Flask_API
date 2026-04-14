"""Face matching port interface.

Requirements: 4.1, 4.2, 5.4 - Port interfaces for external services.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class FaceMatchingBackend(Enum):
    """Face matching backend type."""

    DEEPFACE = "deepface"
    AWS_REKOGNITION = "aws_rekognition"


@dataclass(frozen=True, slots=True)
class FaceMatchingResult:
    """Result from face matching comparison."""

    is_match: bool
    similarity: float
    backend: FaceMatchingBackend
    face1_detected: bool = True
    face2_detected: bool = True
    inference_time_ms: float = 0.0
    error_message: Optional[str] = None

    @property
    def is_successful(self) -> bool:
        """Check if matching completed successfully."""
        return (
            self.face1_detected
            and self.face2_detected
            and self.error_message is None
        )


class FaceMatchingPort(ABC):
    """Port interface for face matching services.

    Implementations:
    - DeepFaceAdapter (local DeepFace)
    - AWSRekognitionAdapter (AWS Rekognition)
    """

    @abstractmethod
    def compare_faces(
        self,
        image1: bytes,
        image2: bytes,
        threshold: float = 0.6,
    ) -> FaceMatchingResult:
        """Compare two face images.

        Args:
            image1: First face image bytes.
            image2: Second face image bytes.
            threshold: Similarity threshold for match (0.0 to 1.0).

        Returns:
            FaceMatchingResult with comparison results.
        """
        pass

    @abstractmethod
    def detect_face(self, image: bytes) -> bool:
        """Check if a face is detected in the image.

        Args:
            image: Image bytes.

        Returns:
            True if face detected, False otherwise.
        """
        pass

    @abstractmethod
    def get_backend(self) -> FaceMatchingBackend:
        """Get the backend type for this adapter."""
        pass
