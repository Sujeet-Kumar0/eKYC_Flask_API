"""ML infrastructure module.

Provides model registry and ML model adapters.

Requirements: 3.9, 4.7, 5.5, 19.1 - Singleton model management and ML adapters.
"""

from kyc_api.infrastructure.ml.classification_adapter import (
    ClassificationAdapter,
    DocumentType,
)
from kyc_api.infrastructure.ml.model_registry import (
    ModelLoadMetrics,
    ModelRegistry,
    StartupMetrics,
    get_model_registry,
)
from kyc_api.infrastructure.ml.segmentation_adapter import SegmentationAdapter
from kyc_api.infrastructure.ml.yolo_detector import (
    AadhaarBackDetector,
    AadhaarFrontDetector,
    PANDetector,
    YOLODetector,
)

__all__ = [
    # Model Registry
    "ModelLoadMetrics",
    "ModelRegistry",
    "StartupMetrics",
    "get_model_registry",
    # Detectors
    "YOLODetector",
    "AadhaarFrontDetector",
    "AadhaarBackDetector",
    "PANDetector",
    # Classification
    "ClassificationAdapter",
    "DocumentType",
    # Segmentation
    "SegmentationAdapter",
]
