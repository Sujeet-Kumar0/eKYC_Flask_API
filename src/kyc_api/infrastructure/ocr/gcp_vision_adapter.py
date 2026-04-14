"""GCP Vision OCR adapter implementing OCRPort.

Requirements: 4.7 - External service adapter in infrastructure layer.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

from kyc_api.application.ports import OCRResult
from kyc_api.application.ports.ocr_port import OCRPort
from kyc_api.infrastructure.errors import ErrorCode, ServerError, TransientError

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class GCPVisionAdapter(OCRPort):
    """GCP Vision API adapter for OCR text extraction.
    
    Requirements: 4.7 - Infrastructure layer external service adapter.
    
    This adapter wraps the Google Cloud Vision API for text extraction
    from document images.
    """
    
    def __init__(
        self,
        credentials_path: Optional[str] = None,
        timeout: int = 30,
    ):
        """Initialize GCP Vision adapter.
        
        Args:
            credentials_path: Path to GCP service account credentials
            timeout: Request timeout in seconds
        """
        self._credentials_path = credentials_path
        self._timeout = timeout
        self._client = None
    
    def _get_client(self):
        """Lazy initialization of Vision client."""
        if self._client is None:
            try:
                from google.cloud import vision
                
                if self._credentials_path:
                    self._client = vision.ImageAnnotatorClient.from_service_account_json(
                        self._credentials_path
                    )
                else:
                    # Use default credentials
                    self._client = vision.ImageAnnotatorClient()
                    
            except ImportError:
                raise ServerError(
                    code=ErrorCode.OCR_SERVICE_FAILED,
                    message="OCR service not available",
                    internal_message="google-cloud-vision not installed",
                )
            except Exception as e:
                raise ServerError(
                    code=ErrorCode.OCR_SERVICE_FAILED,
                    message="OCR service initialization failed",
                    internal_message=str(e),
                    cause=e,
                )
        
        return self._client
    
    def extract_text(self, image: bytes) -> str:
        """Extract text from an image using GCP Vision API.
        
        Args:
            image: Image bytes (JPEG, PNG, etc.)
            
        Returns:
            Extracted text from the image
            
        Raises:
            ServerError: If OCR fails
            TransientError: If service is temporarily unavailable
        """
        try:
            from google.cloud import vision
            from google.api_core import exceptions as gcp_exceptions
            
            client = self._get_client()
            
            # Create image object
            vision_image = vision.Image(content=image)
            
            # Perform text detection
            response = client.text_detection(
                image=vision_image,
                timeout=self._timeout,
            )
            
            # Check for errors
            if response.error.message:
                raise ServerError(
                    code=ErrorCode.OCR_SERVICE_FAILED,
                    message="OCR processing failed",
                    internal_message=response.error.message,
                )
            
            # Extract text
            texts = response.text_annotations
            if not texts:
                logger.debug("No text found in image")
                return ""
            
            # First annotation contains the full text
            full_text = texts[0].description if texts else ""
            
            logger.debug(
                f"OCR extraction complete: {len(full_text)} characters",
                extra={"text_length": len(full_text)},
            )
            
            return full_text
            
        except ImportError:
            raise ServerError(
                code=ErrorCode.OCR_SERVICE_FAILED,
                message="OCR service not available",
                internal_message="google-cloud-vision not installed",
            )
        except gcp_exceptions.DeadlineExceeded as e:
            logger.error(f"GCP Vision timeout: {e}")
            raise TransientError(
                code=ErrorCode.EXTERNAL_SERVICE_TIMEOUT,
                message="OCR service timeout",
                internal_message=str(e),
                cause=e,
            )
        except gcp_exceptions.ServiceUnavailable as e:
            logger.error(f"GCP Vision unavailable: {e}")
            raise TransientError(
                code=ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
                message="OCR service temporarily unavailable",
                internal_message=str(e),
                cause=e,
            )
        except Exception as e:
            logger.error(f"GCP Vision OCR failed: {e}")
            raise ServerError(
                code=ErrorCode.OCR_SERVICE_FAILED,
                message="OCR processing failed",
                internal_message=str(e),
                cause=e,
            )

    def extract_text_with_positions(
        self, image: bytes
    ) -> tuple[OCRResult, list[dict]]:
        pass
