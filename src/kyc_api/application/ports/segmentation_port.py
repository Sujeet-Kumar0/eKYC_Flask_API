"""Segmentation port interface for document segmentation.

Requirements: 4.1, 4.2, 5.4 - Port interfaces for ML models.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True, slots=True)
class SegmentationResult:
    """Result from document segmentation."""

    cropped_image: bytes
    confidence: float
    inference_time_ms: float
    original_width: int
    original_height: int
    crop_x1: int
    crop_y1: int
    crop_x2: int
    crop_y2: int


class SegmentationPort(ABC):
    """Port interface for document segmentation.

    Segments and crops document from background.
    """

    @abstractmethod
    def segment(self, image: bytes, target_class: int) -> SegmentationResult:
        """Segment document from image.

        Args:
            image: Image bytes.
            target_class: Target class ID for segmentation.

        Returns:
            SegmentationResult with cropped document image.
        """
        pass

    @abstractmethod
    def segment_auto(self, image: bytes) -> Optional[SegmentationResult]:
        """Automatically detect and segment document.

        Args:
            image: Image bytes.

        Returns:
            SegmentationResult or None if no document found.
        """
        pass
