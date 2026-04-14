"""Framework-agnostic application port interface.

Requirements: 1.1, 1.4, 1.5 - Framework abstraction layer.

This module defines the ApplicationPort protocol that web frameworks
(Flask, FastAPI, Django) implement to interact with use cases.
The port ensures business logic remains framework-independent.

All request/response types use generated models from openapi_models (Req 5.1).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from openapi_models import (
    AadhaarBackResponse,
    AadhaarFrontResponse,
    AadhaarMaskingResponse,
    FaceMatchRequest,
    FaceMatchResponse,
    ImageRequest,
    LivenessResponse,
    PANResponse,
    ReadinessResponse,
)


@runtime_checkable
class ApplicationPort(Protocol):
    """Port interface that web frameworks implement.
    
    Requirements: 1.1 - Framework-agnostic application interface.
    All request/response types use generated models (Req 5.1).
    
    This protocol defines the contract between web frameworks and
    application use cases. Any framework (Flask, FastAPI, Django)
    can implement this interface to integrate with the application.
    
    Example:
        class FlaskAdapter(ApplicationPort):
            def extract_aadhaar_front(self, request):
                use_case = ExtractAadhaarFrontUseCase(...)
                return use_case.execute(request).response
    """

    def extract_aadhaar_front(self, request: ImageRequest) -> AadhaarFrontResponse:
        """Extract data from Aadhaar front image.
        
        Args:
            request: Request containing image data (base64 or URL)
            
        Returns:
            Response with extracted Aadhaar front data
        """
        ...

    def extract_aadhaar_back(self, request: ImageRequest) -> AadhaarBackResponse:
        """Extract data from Aadhaar back image.
        
        Args:
            request: Request containing image data (base64 or URL)
            
        Returns:
            Response with extracted Aadhaar back data including address
        """
        ...

    def extract_pan(self, request: ImageRequest) -> PANResponse:
        """Extract data from PAN card image.
        
        Args:
            request: Request containing image data (base64 or URL)
            
        Returns:
            Response with extracted PAN data
        """
        ...

    def match_faces(self, request: FaceMatchRequest) -> FaceMatchResponse:
        """Match faces between two images.
        
        Args:
            request: Request containing two images for face matching
            
        Returns:
            Response with match result and similarity score
        """
        ...

    def mask_aadhaar(self, request: ImageRequest) -> AadhaarMaskingResponse:
        """Mask Aadhaar number in image.
        
        Args:
            request: Request containing image data (base64 or URL)
            
        Returns:
            Response with masked image
        """
        ...


class HealthPort(Protocol):
    """Port interface for health check endpoints.
    
    Separate from ApplicationPort as health checks are
    infrastructure concerns, not business logic.
    All response types use generated models (Req 5.1).
    """

    def liveness(self) -> LivenessResponse:
        """Check if the application process is running.
        
        Returns:
            LivenessResponse with status indicating process is alive
        """
        ...

    def readiness(self) -> ReadinessResponse:
        """Check if the application is ready to serve traffic.
        
        Returns:
            ReadinessResponse with status and component health details
        """
        ...
