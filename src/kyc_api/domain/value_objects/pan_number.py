"""PAN number value object with regex validation.

Requirements: 4.1, 9.5 - Domain layer with type-safe value objects.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


class PANValidationError(ValueError):
    """Raised when PAN number validation fails."""

    pass


# PAN format: AAAAA9999A
# - First 5 chars: uppercase letters
# - Next 4 chars: digits
# - Last char: uppercase letter
# Fourth character indicates holder type:
# C=Company, P=Person, H=HUF, F=Firm, A=AOP, T=Trust, etc.
_PAN_PATTERN = re.compile(r"^[A-Z]{3}[ABCFGHLJPTK][A-Z][0-9]{4}[A-Z]$")

_HOLDER_TYPES = {
    "A": "Association of Persons (AOP)",
    "B": "Body of Individuals (BOI)",
    "C": "Company",
    "F": "Firm",
    "G": "Government",
    "H": "Hindu Undivided Family (HUF)",
    "J": "Artificial Juridical Person",
    "L": "Local Authority",
    "P": "Individual/Person",
    "T": "Trust",
    "K": "Krishi (Agriculture)",
}


@dataclass(frozen=True, slots=True)
class PANNumber:
    """Immutable value object representing a valid PAN number.

    PAN (Permanent Account Number) format: AAAAA9999A
    - First 3 chars: Alphabetic series (AAA to ZZZ)
    - 4th char: Holder type (P=Person, C=Company, etc.)
    - 5th char: First letter of holder's surname/name
    - Next 4 chars: Sequential digits (0001 to 9999)
    - Last char: Alphabetic check digit
    """

    value: str

    def __post_init__(self) -> None:
        """Validate the PAN number on creation."""
        # Normalize: uppercase and remove spaces
        normalized = self.value.upper().replace(" ", "")

        if len(normalized) != 10:
            raise PANValidationError(
                f"PAN must be exactly 10 characters, got: {len(normalized)}"
            )

        if not _PAN_PATTERN.match(normalized):
            raise PANValidationError(
                f"Invalid PAN format. Expected: AAAAA9999A, got: {normalized}"
            )

        # Store normalized value
        object.__setattr__(self, "value", normalized)

    @property
    def holder_type_code(self) -> str:
        """Return the holder type code (4th character)."""
        return self.value[3]

    @property
    def holder_type(self) -> str:
        """Return human-readable holder type."""
        return _HOLDER_TYPES.get(self.holder_type_code, "Unknown")

    @property
    def masked(self) -> str:
        """Return masked PAN (XXXXX9999X)."""
        return f"XXXXX{self.value[5:9]}X"

    def __str__(self) -> str:
        return self.value

    @classmethod
    def from_string(cls, value: str) -> "PANNumber":
        """Create PANNumber from string."""
        return cls(value=value)

    @classmethod
    def is_valid(cls, value: str) -> bool:
        """Check if a string is a valid PAN number without raising."""
        try:
            cls(value=value)
            return True
        except PANValidationError:
            return False
