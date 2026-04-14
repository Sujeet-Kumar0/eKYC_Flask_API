"""Face matching infrastructure module.

Provides face matching adapters for DeepFace and AWS Rekognition.

Requirements: 4.7 - External service adapters.
"""

from kyc_api.infrastructure.face_matching.aws_rekognition_adapter import (
    AWSRekognitionAdapter,
)
from kyc_api.infrastructure.face_matching.deepface_adapter import DeepFaceAdapter

__all__ = [
    "AWSRekognitionAdapter",
    "DeepFaceAdapter",
]
