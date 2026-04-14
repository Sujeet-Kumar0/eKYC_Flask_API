"""Text Extractor Service singleton with thread pool.

Requirements: 5.1, 5.3, 5.6 - Singleton with ThreadPoolExecutor.
"""

from __future__ import annotations

import atexit
import logging
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from typing import TYPE_CHECKING, Optional

from kyc_api.application.ports.ocr_port import OCRPort
from kyc_api.infrastructure.logging import run_with_context

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class TextExtractorService:
    """Singleton text extractor with dedicated thread pool.
    
    Requirements: 5.1, 5.3 - Singleton with ThreadPoolExecutor.
    
    This service wraps OCR functionality and provides async text
    extraction using a dedicated thread pool for non-blocking operation.
    """
    
    _instance: Optional["TextExtractorService"] = None
    _lock: threading.Lock = threading.Lock()
    
    def __new__(cls) -> "TextExtractorService":
        """Singleton pattern with thread-safe initialization."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._executor: Optional[ThreadPoolExecutor] = None
                    cls._instance._ocr_adapter: Optional[OCRPort] = None
                    cls._instance._initialized = False
                    cls._instance._max_workers = 4
                    # Register cleanup on application shutdown (Requirement 5.6)
                    atexit.register(cls._instance.shutdown)
        return cls._instance
    
    def initialize(
        self,
        ocr_adapter: OCRPort,
        max_workers: int = 4,
    ) -> None:
        """Initialize the text extractor service.
        
        Args:
            ocr_adapter: OCR port implementation
            max_workers: Maximum thread pool workers
        """
        if self._initialized:
            logger.info("TextExtractorService already initialized")
            return
        
        self._ocr_adapter = ocr_adapter
        self._max_workers = max_workers
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="text_extractor",
        )
        self._initialized = True
        
        logger.info(
            f"TextExtractorService initialized with {max_workers} workers"
        )
    
    def configure(self, ocr_adapter: OCRPort) -> None:
        """Configure the OCR adapter.
        
        Args:
            ocr_adapter: OCR port implementation
        """
        self._ocr_adapter = ocr_adapter
        
        # Initialize executor if not already done
        if self._executor is None:
            self._executor = ThreadPoolExecutor(
                max_workers=self._max_workers,
                thread_name_prefix="text_extractor",
            )
        
        self._initialized = True
        logger.info("TextExtractorService configured with OCR adapter")
    
    def extract_text(self, image: bytes) -> str:
        """Extract text from image synchronously.
        
        Args:
            image: Image bytes
            
        Returns:
            Extracted text
            
        Raises:
            RuntimeError: If service not initialized
        """
        if not self._initialized or self._ocr_adapter is None:
            raise RuntimeError("TextExtractorService not initialized")
        
        return self._ocr_adapter.extract_text(image)
    
    def extract_text_async(self, image: bytes) -> Future[str]:
        """Submit text extraction to thread pool.
        
        Args:
            image: Image bytes
            
        Returns:
            Future containing extracted text
            
        Raises:
            RuntimeError: If service not initialized
        """
        if not self._initialized or self._ocr_adapter is None:
            raise RuntimeError("TextExtractorService not initialized")
        
        if self._executor is None:
            raise RuntimeError("Thread pool not initialized")
        
        # Use run_with_context to preserve request context in thread
        return self._executor.submit(
            run_with_context,
            self._ocr_adapter.extract_text,
            image,
        )
    
    def shutdown(self) -> None:
        """Cleanup resources on shutdown.
        
        Requirement: 5.6 - Proper cleanup via atexit handlers.
        """
        logger.info("Shutting down TextExtractorService")
        
        if hasattr(self, "_executor") and self._executor:
            self._executor.shutdown(wait=True)
            self._executor = None
        
        self._initialized = False
        logger.info("TextExtractorService shutdown complete")
    
    def is_ready(self) -> bool:
        """Check if service is operational.
        
        Returns:
            True if service is ready to process requests
        """
        return (
            self._initialized
            and self._ocr_adapter is not None
            and self._executor is not None
        )


def get_text_extractor_service() -> TextExtractorService:
    """Get the text extractor service singleton."""
    return TextExtractorService()
