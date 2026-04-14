"""Object detection port interface for YOLO.

Requirements: 4.1, 4.2, 5.4 - Port interfaces for ML models.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True, slots=True)
class BoundingBox:
    """Detected object bounding box."""

    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float
    label: int
    label_name: str = ""

    @property
    def width(self) -> int:
        """Width of bounding box."""
        return self.x2 - self.x1

    @property
    def height(self) -> int:
        """Height of bounding box."""
        return self.y2 - self.y1

    @property
    def area(self) -> int:
        """Area of bounding box."""
        return self.width * self.height

    @property
    def center(self) -> tuple[int, int]:
        """Center point of bounding box."""
        return ((self.x1 + self.x2) // 2, (self.y1 + self.y2) // 2)


@dataclass(frozen=True, slots=True)
class DetectionResult:
    """Result from object detection."""

    boxes: List[BoundingBox]
    inference_time_ms: float
    image_width: int
    image_height: int


class ObjectDetectionPort(ABC):
    """Port interface for object detection (YOLO).

    Implementations:
    - YOLODetector for Aadhaar front
    - YOLODetector for Aadhaar back
    - YOLODetector for PAN
    """

    @abstractmethod
    def detect(self, image: bytes) -> DetectionResult:
        """Detect objects in an image.

        Args:
            image: Image bytes.

        Returns:
            DetectionResult with bounding boxes.
        """
        pass

    @abstractmethod
    def detect_with_crop(
        self, image: bytes, target_label: int
    ) -> tuple[DetectionResult, bytes | None]:
        """Detect and crop the target object.

        Args:
            image: Image bytes.
            target_label: Label ID to crop.

        Returns:
            Tuple of (DetectionResult, cropped image bytes or None).
        """
        pass
