"""Address value object with pincode validation.

Requirements: 4.1, 9.5 - Domain layer with type-safe value objects.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


class AddressValidationError(ValueError):
    """Raised when address validation fails."""

    pass


# Indian pincode: 6 digits, first digit 1-9
_PINCODE_PATTERN = re.compile(r"^[1-9][0-9]{5}$")


@dataclass(frozen=True, slots=True)
class Pincode:
    """Immutable value object representing a valid Indian pincode."""

    value: str

    def __post_init__(self) -> None:
        """Validate the pincode on creation."""
        normalized = self.value.replace(" ", "")

        if not _PINCODE_PATTERN.match(normalized):
            raise AddressValidationError(
                f"Invalid pincode format. Must be 6 digits starting with 1-9, got: {normalized}"
            )

        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value

    @classmethod
    def is_valid(cls, value: str) -> bool:
        """Check if a string is a valid pincode without raising."""
        try:
            cls(value=value)
            return True
        except AddressValidationError:
            return False


@dataclass(frozen=True, slots=True)
class Address:
    """Immutable value object representing an address.

    Extracted from Aadhaar back side or other documents.
    """

    care_of: Optional[str] = None
    house: Optional[str] = None
    street: Optional[str] = None
    landmark: Optional[str] = None
    locality: Optional[str] = None
    vtc: Optional[str] = None  # Village/Town/City
    sub_district: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[Pincode] = None
    post_office: Optional[str] = None
    country: str = "India"

    @property
    def full_address(self) -> str:
        """Return formatted full address string."""
        parts = [
            self.care_of,
            self.house,
            self.street,
            self.landmark,
            self.locality,
            self.vtc,
            self.sub_district,
            self.district,
            self.state,
            str(self.pincode) if self.pincode else None,
            self.country,
        ]
        return ", ".join(p for p in parts if p)

    @classmethod
    def from_dict(cls, data: dict[str, str | None]) -> "Address":
        """Create Address from dictionary."""
        pincode_str = data.get("pincode")
        pincode = Pincode(pincode_str) if pincode_str else None

        return cls(
            care_of=data.get("care_of") or data.get("co"),
            house=data.get("house"),
            street=data.get("street"),
            landmark=data.get("landmark") or data.get("lm"),
            locality=data.get("locality") or data.get("loc"),
            vtc=data.get("vtc"),
            sub_district=data.get("sub_district") or data.get("subdist"),
            district=data.get("district") or data.get("dist"),
            state=data.get("state"),
            pincode=pincode,
            post_office=data.get("post_office") or data.get("po"),
            country=data.get("country", "India") or "India",
        )
