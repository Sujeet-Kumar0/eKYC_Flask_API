"""AWS Rekognition adapter implementing FaceMatchingPort.

Requirements: 4.7 - External service adapter in infrastructure layer.
"""

from __future__ import annotations

import logging
from typing import Optional

from kyc_api.application.ports.face_matching_port import FaceMatchingPort, FaceMatchResult
from kyc_api.infrastructure.errors import ErrorCode, ServerError, TransientError

logger = logging.getLogger(__name__)


class AWSRekognitionAdapter(FaceMatchingPort):
    """AWS Rekognition adapter for face matching.
    
    Requirements: 4.7 - Infrastructure layer external service adapter.
    
    This adapter wraps the AWS Rekognition API for face comparison
    between two images.
    """
    
    def __init__(
        self,
        region: str = "ap-south-1",
        similarity_threshold: float = 80.0,
    ):
        """Initialize AWS Rekognition adapter.
        
        Args:
            region: AWS region for Rekognition service
            similarity_threshold: Minimum similarity percentage for match
        """
        self._region = region
        self._similarity_threshold = similarity_threshold
        self._client = None
    
    def _get_client(self):
        """Lazy initialization of Rekognition client."""
        if self._client is None:
            try:
                import boto3
                
                self._client = boto3.client(
                    "rekognition",
                    region_name=self._region,
                )
            except ImportError:
                raise ServerError(
                    code=ErrorCode.FACE_MATCHING_FAILED,
                    message="Face matching service not available",
                    internal_message="boto3 not installed",
                )
            except Exception as e:
                raise ServerError(
                    code=ErrorCode.FACE_MATCHING_FAILED,
                    message="Face matching service initialization failed",
                    internal_message=str(e),
                    cause=e,
                )
        
        return self._client
    
    def compare_faces(self, image1: bytes, image2: bytes) -> FaceMatchResult:
        """Compare faces in two images using AWS Rekognition.
        
        Args:
            image1: Source image bytes (face to match)
            image2: Target image bytes (face to compare against)
            
        Returns:
            FaceMatchResult with comparison details
            
        Raises:
            ServerError: If face matching fails
            TransientError: If service is temporarily unavailable
        """
        try:
            from botocore.exceptions import ClientError, EndpointConnectionError
            
            client = self._get_client()
            
            # Call Rekognition compare_faces
            response = client.compare_faces(
                SourceImage={"Bytes": image1},
                TargetImage={"Bytes": image2},
                SimilarityThreshold=self._similarity_threshold,
            )
            
            # Check for face matches
            face_matches = response.get("FaceMatches", [])
            unmatched_faces = response.get("UnmatchedFaces", [])
            source_face = response.get("SourceImageFace", {})
            
            # Determine if faces were detected
            face1_detected = source_face.get("Confidence", 0) > 0
            face2_detected = len(face_matches) > 0 or len(unmatched_faces) > 0
            
            if not face_matches:
                logger.debug("No face match found in Rekognition response")
                return FaceMatchResult(
                    is_match=False,
                    similarity=0.0,
                    similarity_percentage=0.0,
                    source="aws_rekognition",
                    face1_detected=face1_detected,
                    face2_detected=face2_detected,
                )
            
            # Get the best match
            best_match = max(face_matches, key=lambda x: x.get("Similarity", 0))
            similarity_percentage = best_match.get("Similarity", 0)
            similarity = similarity_percentage / 100.0
            
            is_match = similarity_percentage >= self._similarity_threshold
            
            logger.debug(
                f"Rekognition comparison: match={is_match}, similarity={similarity:.3f}",
                extra={
                    "is_match": is_match,
                    "similarity_percentage": similarity_percentage,
                },
            )
            
            return FaceMatchResult(
                is_match=is_match,
                similarity=similarity,
                similarity_percentage=similarity_percentage,
                source="aws_rekognition",
                face1_detected=face1_detected,
                face2_detected=face2_detected,
            )
            
        except ImportError:
            raise ServerError(
                code=ErrorCode.FACE_MATCHING_FAILED,
                message="Face matching service not available",
                internal_message="boto3 not installed",
            )
        except EndpointConnectionError as e:
            logger.error(f"AWS Rekognition connection error: {e}")
            raise TransientError(
                code=ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
                message="Face matching service temporarily unavailable",
                internal_message=str(e),
                cause=e,
            )
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            error_message = e.response.get("Error", {}).get("Message", str(e))
            
            # Handle specific error codes
            if error_code == "InvalidImageFormatException":
                logger.warning(f"Invalid image format: {error_message}")
                return FaceMatchResult(
                    is_match=False,
                    similarity=0.0,
                    similarity_percentage=0.0,
                    source="aws_rekognition",
                    face1_detected=False,
                    face2_detected=False,
                )
            
            if error_code == "InvalidParameterException":
                # Often means no face detected
                logger.warning(f"Invalid parameter (likely no face): {error_message}")
                return FaceMatchResult(
                    is_match=False,
                    similarity=0.0,
                    similarity_percentage=0.0,
                    source="aws_rekognition",
                    face1_detected="source" not in error_message.lower(),
                    face2_detected="target" not in error_message.lower(),
                )
            
            if error_code in ("ThrottlingException", "ProvisionedThroughputExceededException"):
                logger.error(f"AWS Rekognition throttled: {error_message}")
                raise TransientError(
                    code=ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
                    message="Face matching service temporarily unavailable",
                    internal_message=error_message,
                    cause=e,
                )
            
            logger.error(f"AWS Rekognition error: {error_code} - {error_message}")
            raise ServerError(
                code=ErrorCode.FACE_MATCHING_FAILED,
                message="Face matching failed",
                internal_message=f"{error_code}: {error_message}",
                cause=e,
            )
        except Exception as e:
            logger.error(f"AWS Rekognition comparison failed: {e}")
            raise ServerError(
                code=ErrorCode.FACE_MATCHING_FAILED,
                message="Face matching failed",
                internal_message=str(e),
                cause=e,
            )
