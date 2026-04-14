"""Resource cleanup utilities for memory management.

Implements context managers for image processing, tensor cleanup, and CUDA cache clearing.
Requirements: 18.1, 18.2, 18.3, 18.4, 18.5
"""

from __future__ import annotations

import gc
import logging
from contextlib import contextmanager
from typing import Any, Generator, Optional, TypeVar

import numpy as np

logger = logging.getLogger(__name__)

T = TypeVar("T")


def cleanup_cuda_cache() -> None:
    """Clear CUDA cache if available.
    
    Requirement 18.5: IF CUDA is available, call torch.cuda.empty_cache() after inference.
    """
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            logger.debug("CUDA cache cleared")
    except ImportError:
        pass  # torch not installed
    except Exception as e:
        logger.warning(f"Failed to clear CUDA cache: {e}")


def force_garbage_collection() -> int:
    """Force garbage collection and return number of objects collected.
    
    Requirement 18.1: Perform garbage collection on request-scoped resources.
    """
    collected = gc.collect()
    logger.debug(f"Garbage collection freed {collected} objects")
    return collected


@contextmanager
def ImageProcessingContext(
    image: Optional[np.ndarray] = None,
    cleanup_on_exit: bool = True,
) -> Generator[dict[str, Any], None, None]:
    """Context manager for image processing operations.
    
    Ensures image buffers are released when processing completes.
    
    Requirement 18.3: Release image buffers when image processing completes.
    Requirement 18.4: Implement context managers for resource-heavy operations.
    
    Args:
        image: Optional initial image to track
        cleanup_on_exit: Whether to force cleanup on exit
        
    Yields:
        Dictionary to store intermediate images for cleanup
        
    Example:
        with ImageProcessingContext() as ctx:
            ctx['original'] = load_image(path)
            ctx['processed'] = process(ctx['original'])
            # All images cleaned up on exit
    """
    resources: dict[str, Any] = {}
    if image is not None:
        resources["input"] = image
    
    try:
        yield resources
    finally:
        # Clear all tracked images
        for key in list(resources.keys()):
            img = resources.pop(key, None)
            if img is not None:
                del img
        
        if cleanup_on_exit:
            gc.collect()
            logger.debug("Image processing context cleaned up")


@contextmanager
def TensorContext(
    cleanup_cuda: bool = True,
) -> Generator[dict[str, Any], None, None]:
    """Context manager for tensor operations.
    
    Ensures tensors are released and CUDA cache is cleared after operations.
    
    Requirement 18.2: Release tensor memory when ML inference completes.
    Requirement 18.4: Implement context managers for resource-heavy operations.
    Requirement 18.5: Call torch.cuda.empty_cache() after inference if CUDA available.
    
    Args:
        cleanup_cuda: Whether to clear CUDA cache on exit
        
    Yields:
        Dictionary to store tensors for cleanup
        
    Example:
        with TensorContext() as ctx:
            ctx['input'] = torch.tensor(data)
            ctx['output'] = model(ctx['input'])
            # All tensors cleaned up on exit
    """
    resources: dict[str, Any] = {}
    
    try:
        yield resources
    finally:
        # Delete all tracked tensors
        for key in list(resources.keys()):
            tensor = resources.pop(key, None)
            if tensor is not None:
                try:
                    # Move to CPU first if on GPU to free GPU memory
                    if hasattr(tensor, "cpu"):
                        tensor = tensor.cpu()
                    del tensor
                except Exception as e:
                    logger.warning(f"Failed to cleanup tensor {key}: {e}")
        
        # Clear CUDA cache
        if cleanup_cuda:
            cleanup_cuda_cache()
        
        gc.collect()
        logger.debug("Tensor context cleaned up")



@contextmanager
def InferenceContext(
    model_name: Optional[str] = None,
    cleanup_cuda: bool = True,
    cleanup_images: bool = True,
) -> Generator["InferenceResources", None, None]:
    """Context manager for ML inference operations.
    
    Combines image and tensor cleanup for complete inference lifecycle management.
    
    Requirements: 18.1, 18.2, 18.3, 18.4, 18.5
    
    Args:
        model_name: Optional model name for logging
        cleanup_cuda: Whether to clear CUDA cache on exit
        cleanup_images: Whether to cleanup image buffers
        
    Yields:
        InferenceResources object for tracking resources
        
    Example:
        with InferenceContext(model_name="aadhaar_front") as ctx:
            ctx.add_image("input", image_data)
            ctx.add_tensor("features", model.extract_features(image_data))
            result = model.predict(ctx.tensors["features"])
            # All resources cleaned up on exit
    """
    resources = InferenceResources(model_name)
    
    try:
        yield resources
    finally:
        resources.cleanup(cleanup_cuda=cleanup_cuda, cleanup_images=cleanup_images)


class InferenceResources:
    """Container for tracking inference resources.
    
    Provides structured access to images and tensors during inference,
    with automatic cleanup on context exit.
    """
    
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name
        self.images: dict[str, Any] = {}
        self.tensors: dict[str, Any] = {}
        self._cleaned = False
    
    def add_image(self, name: str, image: Any) -> None:
        """Track an image for cleanup."""
        self.images[name] = image
    
    def add_tensor(self, name: str, tensor: Any) -> None:
        """Track a tensor for cleanup."""
        self.tensors[name] = tensor
    
    def cleanup(
        self,
        cleanup_cuda: bool = True,
        cleanup_images: bool = True,
    ) -> None:
        """Clean up all tracked resources.
        
        Args:
            cleanup_cuda: Whether to clear CUDA cache
            cleanup_images: Whether to cleanup image buffers
        """
        if self._cleaned:
            return
        
        # Clean up tensors first (may be on GPU)
        for key in list(self.tensors.keys()):
            tensor = self.tensors.pop(key, None)
            if tensor is not None:
                try:
                    if hasattr(tensor, "cpu"):
                        tensor = tensor.cpu()
                    del tensor
                except Exception as e:
                    logger.warning(f"Failed to cleanup tensor {key}: {e}")
        
        # Clean up images
        if cleanup_images:
            for key in list(self.images.keys()):
                img = self.images.pop(key, None)
                if img is not None:
                    del img
        
        # Clear CUDA cache
        if cleanup_cuda:
            cleanup_cuda_cache()
        
        # Force garbage collection
        gc.collect()
        
        self._cleaned = True
        logger.debug(
            f"Inference context cleaned up",
            extra={"model_name": self.model_name} if self.model_name else {},
        )
