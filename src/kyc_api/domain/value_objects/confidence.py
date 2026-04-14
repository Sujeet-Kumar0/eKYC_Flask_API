"""Confidence score value object.

Requirements: 4.1 - Domain layer value objects.
"""

from __future__ import annotations

from dataclasses import dataclass


class ConfidenceValidationError(ValueError):
    """Raised when confidence score validation fails."""

    pass


@dataclass(frozen=True, slots=True)
class Confidence:
    """Immutable value object representing a confidence score (0.0 to 1.0)."""

    value: float

    def __post_init__(self) -> None:
        """Validate the confidence score on creation."""
        if not isinstance(self.value, (int, float)):
            raise ConfidenceValidationError(
                f"Confidence must be a number, got: {type(self.value).__name__}"
            )

        if not 0.0 <= self.value <= 1.0:
            raise ConfidenceValidationError(
                f"Confidence must be between 0.0 and 1.0, got: {self.value}"
            )

    @property
    def percentage(self) -> float:
        """Return confidence as percentage (0-100)."""
        return self.value * 100

    @property
    def is_high(self) -> bool:
        """Check if confidence is high (>= 0.8)."""
        return self.value >= 0.8

    @property
    def is_medium(self) -> bool:
        """Check if confidence is medium (0.5 to 0.8)."""
        return 0.5 <= self.value < 0.8

    @property
    def is_low(self) -> bool:
        """Check if confidence is low (< 0.5)."""
        return self.value < 0.5

    def __str__(self) -> str:
        return f"{self.percentage:.1f}%"

    @classmethod
    def from_percentage(cls, percentage: float) -> "Confidence":
        """Create Confidence from percentage value (0-100)."""
        return cls(value=percentage / 100.0)
