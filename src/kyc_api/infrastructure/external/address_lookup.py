"""Address Lookup Service singleton with thread pool.

Requirements: 5.2, 5.3, 5.6 - Singleton with ThreadPoolExecutor.
"""

from __future__ import annotations

import atexit
import logging
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Optional

from kyc_api.application.ports.address_lookup_port import AddressDetails, AddressLookupPort
from kyc_api.infrastructure.logging import run_with_context

logger = logging.getLogger(__name__)


class AddressLookupService:
    """Singleton address lookup with dedicated thread pool.
    
    Requirements: 5.2, 5.3 - Singleton with ThreadPoolExecutor.
    
    This service wraps address lookup functionality and provides async
    pincode lookup using a dedicated thread pool for non-blocking operation.
    """
    
    _instance: Optional["AddressLookupService"] = None
    _lock: threading.Lock = threading.Lock()
    
    def __new__(cls) -> "AddressLookupService":
        """Singleton pattern with thread-safe initialization."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._executor: Optional[ThreadPoolExecutor] = None
                    cls._instance._adapter: Optional[AddressLookupPort] = None
                    cls._instance._initialized = False
                    cls._instance._max_workers = 2
                    # Register cleanup on application shutdown (Requirement 5.6)
                    atexit.register(cls._instance.shutdown)
        return cls._instance
    
    def initialize(
        self,
        adapter: AddressLookupPort,
        max_workers: int = 2,
    ) -> None:
        """Initialize the address lookup service.
        
        Args:
            adapter: Address lookup port implementation
            max_workers: Maximum thread pool workers
        """
        if self._initialized:
            logger.info("AddressLookupService already initialized")
            return
        
        self._adapter = adapter
        self._max_workers = max_workers
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="address_lookup",
        )
        self._initialized = True
        
        logger.info(
            f"AddressLookupService initialized with {max_workers} workers"
        )
    
    def configure(self, adapter: AddressLookupPort) -> None:
        """Configure the address lookup adapter.
        
        Args:
            adapter: Address lookup port implementation
        """
        self._adapter = adapter
        
        # Initialize executor if not already done
        if self._executor is None:
            self._executor = ThreadPoolExecutor(
                max_workers=self._max_workers,
                thread_name_prefix="address_lookup",
            )
        
        self._initialized = True
        logger.info("AddressLookupService configured with adapter")
    
    def lookup_by_pincode(self, pincode: str) -> AddressDetails:
        """Look up address details by pincode synchronously.
        
        Args:
            pincode: Indian postal code
            
        Returns:
            Address details for the pincode
            
        Raises:
            RuntimeError: If service not initialized
        """
        if not self._initialized or self._adapter is None:
            raise RuntimeError("AddressLookupService not initialized")
        
        return self._adapter.lookup_by_pincode(pincode)
    
    def lookup_by_pincode_async(self, pincode: str) -> Future[AddressDetails]:
        """Submit pincode lookup to thread pool.
        
        Args:
            pincode: Indian postal code
            
        Returns:
            Future containing address details
            
        Raises:
            RuntimeError: If service not initialized
        """
        if not self._initialized or self._adapter is None:
            raise RuntimeError("AddressLookupService not initialized")
        
        if self._executor is None:
            raise RuntimeError("Thread pool not initialized")
        
        # Use run_with_context to preserve request context in thread
        return self._executor.submit(
            run_with_context,
            self._adapter.lookup_by_pincode,
            pincode,
        )
    
    def shutdown(self) -> None:
        """Cleanup resources on shutdown.
        
        Requirement: 5.6 - Proper cleanup via atexit handlers.
        """
        logger.info("Shutting down AddressLookupService")
        
        if hasattr(self, "_executor") and self._executor:
            self._executor.shutdown(wait=True)
            self._executor = None
        
        self._initialized = False
        logger.info("AddressLookupService shutdown complete")
    
    def is_ready(self) -> bool:
        """Check if service is operational.
        
        Returns:
            True if service is ready to process requests
        """
        return (
            self._initialized
            and self._adapter is not None
            and self._executor is not None
        )


def get_address_lookup_service() -> AddressLookupService:
    """Get the address lookup service singleton."""
    return AddressLookupService()
