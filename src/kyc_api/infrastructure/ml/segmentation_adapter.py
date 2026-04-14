"""Segmentation adapter implementing SegmentationPort.

Requirements: 4.7 - ML model inference in infrastructure layer.
"""

from __future__ import annotations

import io
import logging
from typing import Tuple

from kyc_api.application.ports.segmentation_port import SegmentationPort
from kyc_api.infrastructure.errors import ErrorCode, ServerError
from kyc_api.infrastructure.ml.model_registry import get_model_registry

logger = logging.getLogger(__name__)


class SegmentationAdapter(SegmentationPort):
    """Document segmentation adapter using YOLO segmentation model.
    
    Requirements: 4.7 - Infrastructure layer ML adapter.
    
    This adapter wraps the segmentation model and provides
    document cropping/extraction from images.
    """
    
    def __init__(self, model_registry=None, model_name: str = "segmentation"):
        """Initialize segmentation adapter.
        
        Args:
            model_registry: Optional ModelRegistry instance (for compatibility)
            model_name: Name of the model in ModelRegistry
        """
        self._model_registry = model_registry
        self._model_name = model_name
    
    def segment(self, image: bytes, target_class: int) -> Tuple[bytes, float]:
        """Segment and crop a document from an image.
        
        Args:
            image: Image bytes (JPEG, PNG, etc.)
            target_class: Target document class to segment
            
        Returns:
            Tuple of (cropped_image_bytes, confidence)
            
        Raises:
            ServerError: If segmentation fails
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
            
            if not results or len(results) == 0:
                logger.warning("Segmentation returned no results")
                return (image, 0.0)  # Return original image
            
            result = results[0]
            
            # Find the target class detection
            if result.boxes is None or len(result.boxes) == 0:
                logger.warning("No objects detected for segmentation")
                return (image, 0.0)
            
            # Find best matching box for target class
            best_box = None
            best_confidence = 0.0
            
            for i, box in enumerate(result.boxes):
                class_id = int(box.cls[0])
                confidence = float(box.conf[0])
                
                if class_id == target_class and confidence > best_confidence:
                    best_box = box
                    best_confidence = confidence
            
            if best_box is None:
                logger.warning(f"Target class {target_class} not found in image")
                return (image, 0.0)
            
            # Crop the image using the bounding box
            cropped_image = self._crop_image(image, best_box)
            
            logger.debug(
                f"Segmentation complete: class={target_class}, conf={best_confidence:.3f}",
                extra={"target_class": target_class, "confidence": best_confidence},
            )
            
            return (cropped_image, best_confidence)
            
        except RuntimeError as e:
            logger.error(f"Model error in segmentation: {e}")
            raise ServerError(
                code=ErrorCode.MODEL_NOT_LOADED,
                message="Segmentation model not available",
                internal_message=str(e),
                cause=e,
            )
        except Exception as e:
            logger.error(f"Segmentation failed: {e}")
            raise ServerError(
                code=ErrorCode.SEGMENTATION_FAILED,
                message="Document segmentation failed",
                internal_message=str(e),
                cause=e,
            )

    def segment_auto(self, image: bytes):
        """Automatically detect and segment document.
        
        Args:
            image: Image bytes.
            
        Returns:
            Tuple of (cropped_image_bytes, confidence) or None if no document found.
        """
        try:
            # Get model from registry
            if self._model_registry is not None:
                registry = self._model_registry
            else:
                registry = get_model_registry()
            model = registry.get_model(self._model_name)
            
            # Run inference
            results = model(image, verbose=False)
            
            if not results or len(results) == 0:
                logger.warning("Auto-segmentation returned no results")
                return None
            
            result = results[0]
            
            if result.boxes is None or len(result.boxes) == 0:
                logger.warning("No objects detected for auto-segmentation")
                return None
            
            # Find the highest confidence detection
            best_box = None
            best_confidence = 0.0
            best_class = -1
            
            for box in result.boxes:
                confidence = float(box.conf[0])
                if confidence > best_confidence:
                    best_box = box
                    best_confidence = confidence
                    best_class = int(box.cls[0])
            
            if best_box is None:
                return None
            
            # Crop the image
            cropped_image = self._crop_image(image, best_box)
            
            logger.debug(
                f"Auto-segmentation complete: class={best_class}, conf={best_confidence:.3f}",
                extra={"detected_class": best_class, "confidence": best_confidence},
            )
            
            return (cropped_image, best_confidence)
            
        except Exception as e:
            logger.error(f"Auto-segmentation failed: {e}")
            return None
    
    def _crop_image(self, image_bytes: bytes, box) -> bytes:
        """Crop image using bounding box coordinates.
        
        Args:
            image_bytes: Original image bytes
            box: YOLO bounding box
            
        Returns:
            Cropped image bytes
        """
        try:
            from PIL import Image
            
            # Load image
            img = Image.open(io.BytesIO(image_bytes))
            
            # Get coordinates
            xyxy = box.xyxy[0].tolist()
            x1, y1, x2, y2 = int(xyxy[0]), int(xyxy[1]), int(xyxy[2]), int(xyxy[3])
            
            # Add small padding
            padding = 5
            x1 = max(0, x1 - padding)
            y1 = max(0, y1 - padding)
            x2 = min(img.width, x2 + padding)
            y2 = min(img.height, y2 + padding)
            
            # Crop
            cropped = img.crop((x1, y1, x2, y2))
            
            # Convert back to bytes
            output = io.BytesIO()
            cropped.save(output, format=img.format or "JPEG")
            return output.getvalue()
            
        except ImportError:
            logger.warning("PIL not available, returning original image")
            return image_bytes
        except Exception as e:
            logger.warning(f"Image cropping failed: {e}, returning original")
            return image_bytes
