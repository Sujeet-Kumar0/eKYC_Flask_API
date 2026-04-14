"""PAN document entity.

Requirements: 4.1, 9.5 - Domain layer entities.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from kyc_api.domain.value_objects.confidence import Confidence
from kyc_api.domain.value_objects.pan_number import PANNumber


@dataclass(frozen=True, slots=True)
class ExtractedField:
    """A field extracted from document with confidence score."""

    text: str
    confidence: Confidence

    @classmethod
    def create(cls, text: str, confidence: float) -> "ExtractedField":
        """Create ExtractedField with raw confidence value."""
        return cls(text=text, confidence=Confidence(confidence))


@dataclass(slots=True)
class PANEntity:
    """Entity representing extracted PAN card data."""

    pan_number: Optional[PANNumber] = None
    pan_number_confidence: Optional[Confidence] = None
    name: Optional[ExtractedField] = None
    father_name: Optional[ExtractedField] = None
    date_of_birth: Optional[ExtractedField] = None
    photo_confidence: Optional[Confidence] = None
    overall_confidence: Optional[Confidence] = None
    is_validated: bool = False

    def to_dict(self) -> dict:
        """Convert entity to dictionary for API response."""
        return {
            "idType": "PAN",
            "confidence": self.overall_confidence.value if self.overall_confidence else 0.0,
            "validated": self.is_validated,
            "details": {
                "panNumber": {
                    "text": str(self.pan_number) if self.pan_number else "",
                    "confidence": (
                        self.pan_number_confidence.value
                        if self.pan_number_confidence
                        else 0.0
                    ),
                },
                "name": self._field_to_dict(self.name),
                "fatherName": self._field_to_dict(self.father_name),
                "DOB": self._field_to_dict(self.date_of_birth),
                "photo": {
                    "confidence": self.photo_confidence.value if self.photo_confidence else 0.0,
                },
                "holderType": self.pan_number.holder_type if self.pan_number else "",
            },
        }

    @staticmethod
    def _field_to_dict(field: Optional[ExtractedField]) -> dict:
        """Convert ExtractedField to dictionary."""
        if field is None:
            return {"text": "", "confidence": 0.0}
        return {"text": field.text, "confidence": field.confidence.value}
