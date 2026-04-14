"""Aadhaar number value object with Verhoeff checksum validation.

Requirements: 4.1, 9.5 - Domain layer with type-safe value objects.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final


# Verhoeff algorithm lookup tables
_VERHOEFF_D: Final[tuple[tuple[int, ...], ...]] = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)

_VERHOEFF_P: Final[tuple[tuple[int, ...], ...]] = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


class AadhaarValidationError(ValueError):
    """Raised when Aadhaar number validation fails."""

    pass


def _verhoeff_checksum(number: str) -> bool:
    """Validate Verhoeff checksum for Aadhaar number."""
    c = 0
    for i, digit in enumerate(reversed(number)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][int(digit)]]
    return c == 0


def _normalize_aadhaar(value: str) -> str:
    """Remove spaces and validate format."""
    # Remove all whitespace
    normalized = re.sub(r"\s+", "", value)
    return normalized


@dataclass(frozen=True, slots=True)
class AadhaarNumber:
    """Immutable value object representing a valid Aadhaar number.

    Aadhaar numbers are 12-digit numbers that:
    - Start with digits 2-9 (not 0 or 1)
    - Pass Verhoeff checksum validation
    """

    value: str

    def __post_init__(self) -> None:
        """Validate the Aadhaar number on creation."""
        normalized = _normalize_aadhaar(self.value)

        # Must be exactly 12 digits
        if not re.match(r"^[0-9]{12}$", normalized):
            raise AadhaarValidationError(
                f"Aadhaar number must be exactly 12 digits, got: {len(normalized)}"
            )

        # First digit must be 2-9
        if normalized[0] in ("0", "1"):
            raise AadhaarValidationError(
                "Aadhaar number cannot start with 0 or 1"
            )

        # Verhoeff checksum validation
        if not _verhoeff_checksum(normalized):
            raise AadhaarValidationError("Invalid Aadhaar checksum")

        # Store normalized value
        object.__setattr__(self, "value", normalized)

    @property
    def masked(self) -> str:
        """Return masked Aadhaar (XXXX XXXX 1234)."""
        return f"XXXX XXXX {self.value[-4:]}"

    @property
    def formatted(self) -> str:
        """Return formatted Aadhaar (1234 5678 9012)."""
        return f"{self.value[:4]} {self.value[4:8]} {self.value[8:]}"

    def __str__(self) -> str:
        return self.formatted

    @classmethod
    def from_string(cls, value: str) -> "AadhaarNumber":
        """Create AadhaarNumber from string, accepting various formats."""
        return cls(value=value)

    @classmethod
    def is_valid(cls, value: str) -> bool:
        """Check if a string is a valid Aadhaar number without raising."""
        try:
            cls(value=value)
            return True
        except AadhaarValidationError:
            return False
