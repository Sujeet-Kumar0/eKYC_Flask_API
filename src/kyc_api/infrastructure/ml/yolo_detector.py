"""YOLO detection adapter implementing ObjectDetectionPort.

Requirements: 4.7 - ML model inference in infrastructure layer.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, List

from kyc_api.application.ports.object_detection_port import BoundingBox, ObjectDetectionPort
from kyc_api.infrastructure.errors import ServerError, ErrorCode
from kyc_api.infrastructure.ml.model_registry import get_model_registry

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class YOLODetector(ObjectDetectionPort):
    """YOLO-based object detection adapter.
    
    Requirements: 4.7 - Infrastructure layer ML adapter.
    
    This adapter wraps YOLO model inference and converts results
    to the port interface format.
    """
    
    def __init__(self, model_registry=None, model_name: str = "aadhaar_front", confidence_threshold: float = 0.5):
        """Initialize YOLO detector.
        
        Args:
            model_registry: Optional ModelRegistry instance (for compatibility)
            model_name: Name of the model in ModelRegistry
            confidence_threshold: Minimum confidence for detections
        """
        self._model_registry = model_registry
        self._model_name = model_name
        self._confidence_threshold = confidence_threshold
    
    def detect(self, image: bytes) -> List[BoundingBox]:
        """Detect objects in an image.
        
        Args:
            image: Image bytes (JPEG, PNG, etc.)
            
        Returns:
            List of detected bounding boxes
            
        Raises:
            ServerError: If detection fails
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
            
            # Convert results to BoundingBox format
            boxes: List[BoundingBox] = []
            
            for result in results:
                if result.boxes is None:
                    continue
                
                for box in result.boxes:
                    confidence = float(box.conf[0])
                    
                    # Filter by confidence threshold
                    if confidence < self._confidence_threshold:
                        continue
                    
                    # Extract coordinates
                    xyxy = box.xyxy[0].tolist()
                    
                    boxes.append(BoundingBox(
                        x1=int(xyxy[0]),
                        y1=int(xyxy[1]),
                        x2=int(xyxy[2]),
                        y2=int(xyxy[3]),
                        confidence=confidence,
                        label=int(box.cls[0]),
                    ))
            
            logger.debug(
                f"YOLO detection complete: {len(boxes)} objects found",
                extra={"model": self._model_name, "detections": len(boxes)},
            )
            
            return boxes
            
        except RuntimeError as e:
            # Model not loaded or registry error
            logger.error(f"Model error in YOLO detection: {e}")
            raise ServerError(
                code=ErrorCode.MODEL_NOT_LOADED,
                message="Detection model not available",
                internal_message=str(e),
                cause=e,
            )
        except Exception as e:
            logger.error(f"YOLO detection failed: {e}")
            raise ServerError(
                code=ErrorCode.MODEL_INFERENCE_FAILED,
                message="Object detection failed",
                internal_message=str(e),
                cause=e,
            )

    def detect_with_crop(self, image: bytes, target_label: int) -> tuple:
        """Detect and crop the target object.
        
        Args:
            image: Image bytes.
            target_label: Label ID to crop.
            
        Returns:
            Tuple of (list of BoundingBox, cropped image bytes or None).
        """
        import io
        
        try:
            boxes = self.detect(image)
            
            # Find the best box for target label
            best_box = None
            best_confidence = 0.0
            
            for box in boxes:
                if box.label == target_label and box.confidence > best_confidence:
                    best_box = box
                    best_confidence = box.confidence
            
            if best_box is None:
                return (boxes, None)
            
            # Crop the image
            try:
                from PIL import Image
                
                img = Image.open(io.BytesIO(image))
                
                # Add small padding
                padding = 5
                x1 = max(0, best_box.x1 - padding)
                y1 = max(0, best_box.y1 - padding)
                x2 = min(img.width, best_box.x2 + padding)
                y2 = min(img.height, best_box.y2 + padding)
                
                cropped = img.crop((x1, y1, x2, y2))
                
                output = io.BytesIO()
                cropped.save(output, format=img.format or "JPEG")
                return (boxes, output.getvalue())
                
            except ImportError:
                logger.warning("PIL not available for cropping")
                return (boxes, None)
                
        except Exception as e:
            logger.error(f"detect_with_crop failed: {e}")
            return ([], None)


class AadhaarFrontDetector(YOLODetector):
    """YOLO detector for Aadhaar front card fields."""
    
    def __init__(self, confidence_threshold: float = 0.5):
        super().__init__("aadhaar_front", confidence_threshold)


class AadhaarBackDetector(YOLODetector):
    """YOLO detector for Aadhaar back card fields."""
    
    def __init__(self, confidence_threshold: float = 0.5):
        super().__init__("aadhaar_back", confidence_threshold)


class PANDetector(YOLODetector):
    """YOLO detector for PAN card fields."""
    
    def __init__(self, confidence_threshold: float = 0.5):
        super().__init__("pan", confidence_threshold)
