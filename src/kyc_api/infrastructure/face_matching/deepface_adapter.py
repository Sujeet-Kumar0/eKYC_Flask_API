"""DeepFace adapter implementing FaceMatchingPort.

Requirements: 4.7 - External service adapter in infrastructure layer.
"""

from __future__ import annotations

import io
import logging
import tempfile
from pathlib import Path
from typing import Optional

from kyc_api.application.ports.face_matching_port import FaceMatchingPort, FaceMatchResult
from kyc_api.infrastructure.errors import ErrorCode, ServerError

logger = logging.getLogger(__name__)


class DeepFaceAdapter(FaceMatchingPort):
    """DeepFace library adapter for face matching.
    
    Requirements: 4.7 - Infrastructure layer external service adapter.
    
    This adapter wraps the DeepFace library for face comparison
    between two images.
    """
    
    def __init__(
        self,
        model_name: str = "VGG-Face",
        detector_backend: str = "opencv",
        distance_metric: str = "cosine",
        threshold: Optional[float] = None,
    ):
        """Initialize DeepFace adapter.
        
        Args:
            model_name: Face recognition model (VGG-Face, Facenet, etc.)
            detector_backend: Face detector (opencv, ssd, mtcnn, etc.)
            distance_metric: Distance metric (cosine, euclidean, etc.)
            threshold: Custom threshold for matching (None uses model default)
        """
        self._model_name = model_name
        self._detector_backend = detector_backend
        self._distance_metric = distance_metric
        self._threshold = threshold
    
    def compare_faces(self, image1: bytes, image2: bytes) -> FaceMatchResult:
        """Compare faces in two images.
        
        Args:
            image1: First image bytes
            image2: Second image bytes
            
        Returns:
            FaceMatchResult with comparison details
            
        Raises:
            ServerError: If face matching fails
        """
        try:
            from deepface import DeepFace
            
            # DeepFace requires file paths, so we need to save temporarily
            with tempfile.TemporaryDirectory() as temp_dir:
                img1_path = Path(temp_dir) / "image1.jpg"
                img2_path = Path(temp_dir) / "image2.jpg"
                
                img1_path.write_bytes(image1)
                img2_path.write_bytes(image2)
                
                # Perform verification
                result = DeepFace.verify(
                    img1_path=str(img1_path),
                    img2_path=str(img2_path),
                    model_name=self._model_name,
                    detector_backend=self._detector_backend,
                    distance_metric=self._distance_metric,
                    enforce_detection=False,  # Don't fail if face not detected
                )
                
                # Extract results
                is_match = result.get("verified", False)
                distance = result.get("distance", 1.0)
                threshold = result.get("threshold", 0.4)
                
                # Convert distance to similarity (1 - distance for cosine)
                if self._distance_metric == "cosine":
                    similarity = 1 - distance
                else:
                    # For euclidean, normalize to 0-1 range
                    similarity = max(0, 1 - (distance / threshold))
                
                similarity_percentage = similarity * 100
                
                # Check if faces were detected
                face1_detected = True
                face2_detected = True
                
                # DeepFace may return facial_areas info
                facial_areas = result.get("facial_areas", {})
                if facial_areas:
                    face1_detected = facial_areas.get("img1") is not None
                    face2_detected = facial_areas.get("img2") is not None
                
                logger.debug(
                    f"DeepFace comparison: match={is_match}, similarity={similarity:.3f}",
                    extra={
                        "is_match": is_match,
                        "similarity": similarity,
                        "distance": distance,
                    },
                )
                
                return FaceMatchResult(
                    is_match=is_match,
                    similarity=similarity,
                    similarity_percentage=similarity_percentage,
                    source="deepface",
                    face1_detected=face1_detected,
                    face2_detected=face2_detected,
                )
                
        except ImportError:
            raise ServerError(
                code=ErrorCode.FACE_MATCHING_FAILED,
                message="Face matching service not available",
                internal_message="deepface not installed",
            )
        except ValueError as e:
            # DeepFace raises ValueError for face detection issues
            error_msg = str(e).lower()
            
            if "face could not be detected" in error_msg:
                logger.warning(f"Face not detected: {e}")
                return FaceMatchResult(
                    is_match=False,
                    similarity=0.0,
                    similarity_percentage=0.0,
                    source="deepface",
                    face1_detected="img1" not in error_msg,
                    face2_detected="img2" not in error_msg,
                )
            
            raise ServerError(
                code=ErrorCode.FACE_MATCHING_FAILED,
                message="Face matching failed",
                internal_message=str(e),
                cause=e,
            )
        except Exception as e:
            logger.error(f"DeepFace comparison failed: {e}")
            raise ServerError(
                code=ErrorCode.FACE_MATCHING_FAILED,
                message="Face matching failed",
                internal_message=str(e),
                cause=e,
            )
