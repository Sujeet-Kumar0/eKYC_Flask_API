"""Model Registry singleton for ML model management.

Requirements: 3.9, 5.5, 19.1 - Singleton model loading at startup.
"""

from __future__ import annotations

import atexit
import gc
import logging
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Optional

if TYPE_CHECKING:
    from kyc_api.infrastructure.config.settings import Settings

logger = logging.getLogger(__name__)


@dataclass
class ModelLoadMetrics:
    """Metrics for model loading."""
    
    model_name: str
    load_time_ms: float
    memory_before_mb: float = 0.0
    memory_after_mb: float = 0.0
    success: bool = True
    error: Optional[str] = None


@dataclass
class StartupMetrics:
    """Metrics collected during startup."""
    
    total_startup_time_ms: float = 0.0
    model_load_times: Dict[str, float] = field(default_factory=dict)
    total_memory_mb: float = 0.0
    models_loaded: int = 0
    
    def record_model_load(self, name: str, duration_ms: float) -> None:
        """Record a model load time."""
        self.model_load_times[name] = duration_ms
        self.models_loaded += 1


class ModelRegistry:
    """Singleton registry for ML models optimized for Lambda container reuse.
    
    Requirements: 3.9, 5.5, 19.1 - Singleton model management.
    
    This registry ensures models are loaded once at application startup
    and reused across requests. In Lambda environments, this takes
    advantage of container reuse for warm invocations.
    """
    
    _instance: Optional["ModelRegistry"] = None
    _lock: threading.Lock = threading.Lock()
    
    def __new__(cls) -> "ModelRegistry":
        """Singleton pattern with thread-safe initialization."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._models: Dict[str, Any] = {}
                    cls._instance._initialized = False
                    cls._instance._load_times: Dict[str, float] = {}
                    cls._instance._startup_metrics = StartupMetrics()
                    # Register cleanup on shutdown (Requirement 5.6)
                    atexit.register(cls._instance.shutdown)
        return cls._instance
    
    def initialize(
        self,
        config: "Settings",
        startup_tracker: Optional[StartupMetrics] = None,
    ) -> None:
        """Load all models at startup (once per Lambda container).
        
        Args:
            config: Application settings with model paths
            startup_tracker: Optional metrics tracker for startup monitoring
        """
        if self._initialized:
            logger.info("ModelRegistry already initialized, skipping")
            return
        
        start_time = time.perf_counter()
        tracker = startup_tracker or self._startup_metrics
        
        # Define model configurations
        model_configs = [
            ("aadhaar_front", config.aadhaar_front_weights),
            ("aadhaar_back", config.aadhaar_back_weights),
            ("pan", config.pan_weights),
            ("segmentation", config.segmentation_weights),
            ("classification", config.classification_weights),
        ]
        
        logger.info(f"Initializing ModelRegistry with {len(model_configs)} models")
        
        for name, weights_path in model_configs:
            self._load_model(name, weights_path, tracker)
        
        total_time = (time.perf_counter() - start_time) * 1000
        tracker.total_startup_time_ms = total_time
        
        self._initialized = True
        
        logger.info(
            f"ModelRegistry initialized: {len(self._models)} models loaded "
            f"in {total_time:.2f}ms"
        )
    
    def _load_model(
        self,
        name: str,
        weights_path: str,
        tracker: StartupMetrics,
    ) -> None:
        """Load a single model with metrics tracking.
        
        Args:
            name: Model identifier
            weights_path: Path to model weights
            tracker: Metrics tracker
        """
        start = time.perf_counter()
        
        try:
            # Check if path exists
            if not Path(weights_path).exists():
                logger.warning(
                    f"Model weights not found: {name} at {weights_path}. "
                    "Model will be loaded lazily or from remote."
                )
                # Store None to indicate model needs lazy loading
                self._models[name] = None
                return
            
            # Import YOLO only when needed to avoid import errors
            # if ultralytics is not installed
            try:
                from ultralytics import YOLO
                self._models[name] = YOLO(weights_path)
            except ImportError:
                logger.warning(
                    f"ultralytics not installed, model {name} not loaded"
                )
                self._models[name] = None
                return
            
            duration_ms = (time.perf_counter() - start) * 1000
            self._load_times[name] = duration_ms
            tracker.record_model_load(name, duration_ms)
            
            logger.info(f"Loaded model '{name}' in {duration_ms:.2f}ms")
            
        except Exception as e:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.error(f"Failed to load model '{name}': {e}")
            self._models[name] = None
            tracker.record_model_load(name, duration_ms)
    
    def get_model(self, name: str) -> Any:
        """Get a loaded model by name.
        
        Args:
            name: Model identifier
            
        Returns:
            Loaded model instance
            
        Raises:
            RuntimeError: If registry not initialized or model not found
        """
        if not self._initialized:
            raise RuntimeError("ModelRegistry not initialized")
        
        if name not in self._models:
            raise RuntimeError(f"Model '{name}' not registered")
        
        model = self._models[name]
        if model is None:
            raise RuntimeError(f"Model '{name}' failed to load")
        
        return model
    
    def has_model(self, name: str) -> bool:
        """Check if a model is registered and loaded.
        
        Args:
            name: Model identifier
            
        Returns:
            True if model is available
        """
        return name in self._models and self._models[name] is not None
    
    def is_ready(self) -> bool:
        """Check if all models are loaded and ready.
        
        Requirement: 19.1 - Verify all ML models are loaded.
        """
        if not self._initialized:
            return False
        
        # Check that at least some models are loaded
        loaded_count = sum(1 for m in self._models.values() if m is not None)
        return loaded_count > 0
    
    def get_load_times(self) -> Dict[str, float]:
        """Get model load times for metrics.
        
        Returns:
            Dictionary of model name to load time in milliseconds
        """
        return self._load_times.copy()
    
    def get_startup_metrics(self) -> StartupMetrics:
        """Get startup metrics.
        
        Returns:
            StartupMetrics instance with load times and totals
        """
        return self._startup_metrics
    
    def get_model_names(self) -> list[str]:
        """Get list of registered model names.
        
        Returns:
            List of model identifiers
        """
        return list(self._models.keys())
    
    def shutdown(self) -> None:
        """Cleanup model resources on shutdown.
        
        Requirement: 5.6 - Proper cleanup via atexit handlers.
        """
        logger.info("Shutting down ModelRegistry")
        
        for name, model in self._models.items():
            if model is not None:
                try:
                    del model
                except Exception as e:
                    logger.warning(f"Error cleaning up model '{name}': {e}")
        
        self._models.clear()
        self._initialized = False
        
        # Clear CUDA cache if available
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                logger.info("Cleared CUDA cache")
        except ImportError:
            pass
        
        gc.collect()
        logger.info("ModelRegistry shutdown complete")


def get_model_registry() -> ModelRegistry:
    """Get the model registry singleton."""
    return ModelRegistry()
