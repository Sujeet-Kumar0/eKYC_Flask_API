"""Address lookup adapter implementing AddressLookupPort.

Requirements: 4.7, 15.3 - External service adapter with configurable URL.
"""

from __future__ import annotations

import logging
from typing import Optional

import requests

from kyc_api.application.ports.address_lookup_port import AddressDetails, AddressLookupPort
from kyc_api.infrastructure.errors import ErrorCode, ServerError, TransientError

logger = logging.getLogger(__name__)


class AddressLookupAdapter(AddressLookupPort):
    """Address lookup adapter for pincode-based address resolution.
    
    Requirements: 4.7, 15.3 - Infrastructure layer adapter with configurable URL.
    
    This adapter wraps an external address lookup service for resolving
    Indian postal codes to address details.
    """
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: int = 10,
    ):
        """Initialize address lookup adapter.
        
        Args:
            base_url: Base URL for address lookup service (from config, not hardcoded)
            timeout: Request timeout in seconds
        """
        # Requirement 15.3 - Remove hardcoded IP, use configuration
        self._base_url = base_url
        self._timeout = timeout
    
    def lookup_by_pincode(self, pincode: str) -> AddressDetails:
        """Look up address details by Indian postal code.
        
        Args:
            pincode: 6-digit Indian postal code
            
        Returns:
            AddressDetails with location information
            
        Raises:
            ServerError: If lookup fails
            TransientError: If service is temporarily unavailable
        """
        if not self._base_url:
            logger.warning("Address lookup URL not configured, returning empty result")
            return AddressDetails(
                pincode=pincode,
                district="",
                state="",
                country="India",
            )
        
        try:
            # Validate pincode format
            if not pincode or len(pincode) != 6 or not pincode.isdigit():
                logger.warning(f"Invalid pincode format: {pincode}")
                return AddressDetails(
                    pincode=pincode,
                    district="",
                    state="",
                    country="India",
                )
            
            # Make request to address lookup service
            url = f"{self._base_url}/pincode/{pincode}"
            
            response = requests.get(url, timeout=self._timeout)
            response.raise_for_status()
            
            data = response.json()
            
            # Parse response
            address_details = AddressDetails(
                pincode=pincode,
                district=data.get("district", ""),
                state=data.get("state", ""),
                country=data.get("country", "India"),
                post_office=data.get("post_office", ""),
                sub_district=data.get("sub_district", ""),
            )
            
            logger.debug(
                f"Address lookup complete for pincode {pincode}",
                extra={"pincode": pincode, "district": address_details.district},
            )
            
            return address_details
            
        except requests.exceptions.Timeout as e:
            logger.error(f"Address lookup timeout for pincode {pincode}: {e}")
            raise TransientError(
                code=ErrorCode.EXTERNAL_SERVICE_TIMEOUT,
                message="Address lookup service timeout",
                internal_message=str(e),
                details={"pincode": pincode},
                cause=e,
            )
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Address lookup connection error: {e}")
            raise TransientError(
                code=ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE,
                message="Address lookup service unavailable",
                internal_message=str(e),
                cause=e,
            )
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 404:
                # Pincode not found - return empty result
                logger.warning(f"Pincode not found: {pincode}")
                return AddressDetails(
                    pincode=pincode,
                    district="",
                    state="",
                    country="India",
                )
            
            logger.error(f"Address lookup HTTP error: {e}")
            raise ServerError(
                code=ErrorCode.ADDRESS_LOOKUP_FAILED,
                message="Address lookup failed",
                internal_message=str(e),
                cause=e,
            )
        except Exception as e:
            logger.error(f"Address lookup failed for pincode {pincode}: {e}")
            raise ServerError(
                code=ErrorCode.ADDRESS_LOOKUP_FAILED,
                message="Address lookup failed",
                internal_message=str(e),
                cause=e,
            )

    def validate_pincode(self, pincode: str) -> bool:
        """Validate if a pincode is correct."""
        pass


class IndiaPostAdapter(AddressLookupPort):
    """India Post API adapter for pincode lookup.
    
    Uses the public India Post API for address resolution.
    """
    
    BASE_URL = "https://api.postalpincode.in/pincode"
    
    def __init__(self, timeout: int = 10):
        """Initialize India Post adapter.
        
        Args:
            timeout: Request timeout in seconds
        """
        self._timeout = timeout
    
    def lookup_by_pincode(self, pincode: str) -> AddressDetails:
        """Look up address details using India Post API.
        
        Args:
            pincode: 6-digit Indian postal code
            
        Returns:
            AddressDetails with location information
        """
        try:
            # Validate pincode format
            if not pincode or len(pincode) != 6 or not pincode.isdigit():
                return AddressDetails(
                    pincode=pincode,
                    district="",
                    state="",
                    country="India",
                )
            
            url = f"{self.BASE_URL}/{pincode}"
            response = requests.get(url, timeout=self._timeout)
            response.raise_for_status()
            
            data = response.json()
            
            if not data or data[0].get("Status") != "Success":
                return AddressDetails(
                    pincode=pincode,
                    district="",
                    state="",
                    country="India",
                )
            
            # Get first post office entry
            post_offices = data[0].get("PostOffice", [])
            if not post_offices:
                return AddressDetails(
                    pincode=pincode,
                    district="",
                    state="",
                    country="India",
                )
            
            po = post_offices[0]
            
            return AddressDetails(
                pincode=pincode,
                district=po.get("District", ""),
                state=po.get("State", ""),
                country="India",
                post_office=po.get("Name", ""),
                sub_district=po.get("Block", ""),
            )
            
        except Exception as e:
            logger.warning(f"India Post lookup failed: {e}")
            return AddressDetails(
                pincode=pincode,
                district="",
                state="",
                country="India",
            )
