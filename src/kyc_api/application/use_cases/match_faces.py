"""Face matching use case.

Requirements: 4.1, 4.2 - Application layer use case orchestration.
Requirements: 5.1, 5.3 - Use generated models from openapi_models.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from openapi_models import FaceMatchData, FaceMatchRequest, FaceMatchResponse

from kyc_api.application.ports.face_matching_port import (
    FaceMatchingBackend,
    FaceMatchingPort,
)
from kyc_api.application.utils import load_image_bytes

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


@dataclass
class MatchFacesResult:
    """Result from face matching."""
    
    response: FaceMatchResponse
    backend_used: str = ""
    fallback_used: bool = False


class MatchFacesUseCase:
    """Use case for matching faces between two images.
    
    Requirements: 4.1, 4.2 - Application layer orchestration.
    Requirements: 5.1, 5.3 - Use generated models from openapi_models.
    
    This use case orchestrates:
    1. Primary face matching (DeepFace)
    2. Fallback to AWS Rekognition if primary fails
    """
    
    def __init__(
        self,
        primary_matcher: FaceMatchingPort,
        fallback_matcher: Optional[FaceMatchingPort] = None,
        use_aws_fallback: bool = True,
        default_threshold: float = 0.6,
    ):
        """Initialize use case with face matching ports.
        
        Args:
            primary_matcher: Primary face matching port (DeepFace)
            fallback_matcher: Fallback face matching port (AWS Rekognition)
            use_aws_fallback: Whether to use AWS fallback on primary failure
            default_threshold: Default similarity threshold for matching
        """
        self._primary_matcher = primary_matcher
        self._fallback_matcher = fallback_matcher
        self._use_aws_fallback = use_aws_fallback
        self._default_threshold = default_threshold
    
    def execute(self, request: FaceMatchRequest) -> MatchFacesResult:
        """Execute face matching between two images.
        
        Args:
            request: FaceMatchRequest with image1 and image2 (base64 or URL strings)
            
        Returns:
            MatchFacesResult with comparison results
        """
        logger.info("Starting face matching")
        
        # Load image bytes from request (image1 and image2 are strings)
        image1_bytes = load_image_bytes(request.image1)
        image2_bytes = load_image_bytes(request.image2)
        
        fallback_used = False
        backend_used = ""
        threshold = self._default_threshold
        
        # Try primary matcher first
        try:
            result = self._primary_matcher.compare_faces(
                image1_bytes,
                image2_bytes,
                threshold=threshold,
            )
            backend_used = self._primary_matcher.get_backend().value
            
            if result.is_successful:
                logger.info(
                    "Face matching complete (primary)",
                    extra={
                        "is_match": result.is_match,
                        "similarity": result.similarity,
                        "backend": backend_used,
                    },
                )
                return self._create_result(result, backend_used, fallback_used, threshold)
            
            # Primary failed, try fallback if available
            if self._use_aws_fallback and self._fallback_matcher:
                logger.info("Primary matcher failed, trying fallback")
                fallback_used = True
                
        except Exception as e:
            logger.warning(f"Primary face matching failed: {e}")
            
            if self._use_aws_fallback and self._fallback_matcher:
                logger.info("Primary matcher error, trying fallback")
                fallback_used = True
            else:
                # No fallback, return error response
                return MatchFacesResult(
                    response=FaceMatchResponse(
                        status=-1,
                        message=f"Face matching failed: {str(e)}",
                        data=FaceMatchData(
                            is_match=False,
                            confidence=0.0,
                            threshold=threshold,
                        ),
                    ),
                    backend_used="none",
                    fallback_used=False,
                )
        
        # Try fallback matcher
        if fallback_used and self._fallback_matcher:
            try:
                result = self._fallback_matcher.compare_faces(
                    image1_bytes,
                    image2_bytes,
                    threshold=threshold,
                )
                backend_used = self._fallback_matcher.get_backend().value
                
                logger.info(
                    "Face matching complete (fallback)",
                    extra={
                        "is_match": result.is_match,
                        "similarity": result.similarity,
                        "backend": backend_used,
                    },
                )
                return self._create_result(result, backend_used, fallback_used, threshold)
                
            except Exception as e:
                logger.error(f"Fallback face matching also failed: {e}")
                return MatchFacesResult(
                    response=FaceMatchResponse(
                        status=-1,
                        message=f"Face matching failed: {str(e)}",
                        data=FaceMatchData(
                            is_match=False,
                            confidence=0.0,
                            threshold=threshold,
                        ),
                    ),
                    backend_used="none",
                    fallback_used=True,
                )
        
        # Should not reach here, but return error just in case
        return MatchFacesResult(
            response=FaceMatchResponse(
                status=-1,
                message="Face matching failed",
                data=FaceMatchData(
                    is_match=False,
                    confidence=0.0,
                    threshold=threshold,
                ),
            ),
            backend_used="none",
            fallback_used=False,
        )
    
    def _create_result(
        self,
        match_result,
        backend_used: str,
        fallback_used: bool,
        threshold: float,
    ) -> MatchFacesResult:
        """Create MatchFacesResult from port result.
        
        Args:
            match_result: Result from face matching port
            backend_used: Name of the backend used
            fallback_used: Whether fallback was used
            threshold: Similarity threshold used
            
        Returns:
            MatchFacesResult with response using generated models
        """
        # Create the data object using generated model
        data = FaceMatchData(
            is_match=match_result.is_match,
            confidence=match_result.similarity,
            threshold=threshold,
        )
        
        # Create the response using generated model
        response = FaceMatchResponse(
            status=1 if match_result.is_successful else -1,
            message="Success" if match_result.is_successful else "Face matching failed",
            data=data,
        )
        
        return MatchFacesResult(
            response=response,
            backend_used=backend_used,
            fallback_used=fallback_used,
        )
