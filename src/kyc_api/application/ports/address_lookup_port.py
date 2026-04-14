"""Address lookup port interface.

Requirements: 4.1, 4.2, 5.4 - Port interfaces for external services.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True, slots=True)
class AddressDetails:
    """Address details from pincode lookup."""

    pincode: str
    post_office: str
    district: str
    state: str
    country: str = "India"
    division: Optional[str] = None
    region: Optional[str] = None
    block: Optional[str] = None
    branch_type: Optional[str] = None  # B.O., S.O., H.O.


@dataclass(frozen=True, slots=True)
class AddressLookupResult:
    """Result from address lookup."""

    found: bool
    addresses: list[AddressDetails]
    error_message: Optional[str] = None

    @property
    def primary_address(self) -> Optional[AddressDetails]:
        """Get the primary (first) address result."""
        return self.addresses[0] if self.addresses else None


class AddressLookupPort(ABC):
    """Port interface for address lookup services.

    Looks up address details by pincode.
    """

    @abstractmethod
    def lookup_by_pincode(self, pincode: str) -> AddressLookupResult:
        """Look up address details by pincode.

        Args:
            pincode: 6-digit Indian pincode.

        Returns:
            AddressLookupResult with address details.
        """
        pass

    @abstractmethod
    def validate_pincode(self, pincode: str) -> bool:
        """Validate if a pincode exists.

        Args:
            pincode: 6-digit Indian pincode.

        Returns:
            True if pincode is valid and exists.
        """
        pass
