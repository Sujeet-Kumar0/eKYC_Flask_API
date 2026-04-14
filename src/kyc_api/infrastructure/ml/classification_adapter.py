"""Classification adapter implementing ClassificationPort.

Requirements: 4.7 - ML model inference in infrastructure layer.
"""

from __future__ import annotations

import logging
from typing import Tuple

from kyc_api.application.ports.classification_port import ClassificationPort
from kyc_api.infrastructure.errors import ErrorCode, ServerError
from kyc_api.infrastructure.ml.model_registry import get_model_registry

logger = logging.getLogger(__name__)


class ClassificationAdapter(ClassificationPort):
    """Document classification adapter using YOLO classification model.
    
    Requirements: 4.7 - Infrastructure layer ML adapter.
    
    This adapter wraps the classification model and provides
    document type classification.
    """
    
    def __init__(self, model_registry=None, model_name: str = "classification"):
        """Initialize classification adapter.
        
        Args:
            model_registry: Optional ModelRegistry instance (for compatibility)
            model_name: Name of the model in ModelRegistry
        """
        self._model_registry = model_registry
        self._model_name = model_name
    
    def classify(self, image: bytes) -> Tuple[int, float]:
        """Classify a document image.
        
        Args:
            image: Image bytes (JPEG, PNG, etc.)
            
        Returns:
            Tuple of (class_id, confidence)
            
        Raises:
            ServerError: If classification fails
        """
        try:
            # Get model from registry (use passed registry or global)
            if self._model_registry is not None:
                registry = self._model_registry
            else:
                registry = get_model_registry()
            model = registry.get_model(self._model_name)
            
            # Run inference
            results = model(image, verbose=False)
            
            # Extract classification result
            if not results or len(results) == 0:
                logger.warning("Classification returned no results")
                return (-1, 0.0)
            
            result = results[0]
            
            # Get top prediction
            if hasattr(result, "probs") and result.probs is not None:
                probs = result.probs
                top_class = int(probs.top1)
                confidence = float(probs.top1conf)
                
                logger.debug(
                    f"Classification complete: class={top_class}, conf={confidence:.3f}",
                    extra={"class_id": top_class, "confidence": confidence},
                )
                
                return (top_class, confidence)
            
            logger.warning("Classification result has no probability data")
            return (-1, 0.0)
            
        except RuntimeError as e:
            logger.error(f"Model error in classification: {e}")
            raise ServerError(
                code=ErrorCode.MODEL_NOT_LOADED,
                message="Classification model not available",
                internal_message=str(e),
                cause=e,
            )
        except Exception as e:
            logger.error(f"Classification failed: {e}")
            raise ServerError(
                code=ErrorCode.CLASSIFICATION_FAILED,
                message="Document classification failed",
                internal_message=str(e),
                cause=e,
            )

    def get_supported_types(self) -> list:
        """Get list of supported document types.
        
        Returns:
            List of DocumentType values this adapter can classify.
        """
        from kyc_api.application.ports.classification_port import DocumentType as PortDocType
        return [
            PortDocType.AADHAAR_FRONT,
            PortDocType.AADHAAR_BACK,
            PortDocType.PAN,
            PortDocType.PASSPORT_FRONT,
            PortDocType.PASSPORT_BACK,
        ]


# Document type constants
class DocumentType:
    """Document type class IDs from classification model."""
    
    AADHAAR_FRONT = 0
    AADHAAR_BACK = 1
    PAN = 2
    PASSPORT_FRONT = 3
    PASSPORT_BACK = 4
    UNKNOWN = -1
    
    @classmethod
    def get_name(cls, class_id: int) -> str:
        """Get human-readable name for class ID."""
        names = {
            cls.AADHAAR_FRONT: "Aadhaar Front",
            cls.AADHAAR_BACK: "Aadhaar Back",
            cls.PAN: "PAN Card",
            cls.PASSPORT_FRONT: "Passport Front",
            cls.PASSPORT_BACK: "Passport Back",
            cls.UNKNOWN: "Unknown",
        }
        return names.get(class_id, "Unknown")
