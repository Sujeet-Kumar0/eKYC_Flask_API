"""Aadhaar document entities.

Requirements: 4.1, 9.5 - Domain layer entities.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from kyc_api.domain.value_objects.aadhaar_number import AadhaarNumber
from kyc_api.domain.value_objects.address import Address
from kyc_api.domain.value_objects.confidence import Confidence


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
class AadhaarFrontEntity:
    """Entity representing extracted Aadhaar front side data."""

    aadhaar_number: Optional[AadhaarNumber] = None
    aadhaar_number_confidence: Optional[Confidence] = None
    name: Optional[ExtractedField] = None
    gender: Optional[ExtractedField] = None
    date_of_birth: Optional[ExtractedField] = None
    issue_date: Optional[ExtractedField] = None
    vid: Optional[ExtractedField] = None
    photo_confidence: Optional[Confidence] = None
    overall_confidence: Optional[Confidence] = None
    is_validated: bool = False

    def to_dict(self) -> dict:
        """Convert entity to dictionary for API response."""
        return {
            "idType": "AADHAAR_FRONT",
            "confidence": self.overall_confidence.value if self.overall_confidence else 0.0,
            "validated": self.is_validated,
            "details": {
                "name": self._field_to_dict(self.name),
                "gender": self._field_to_dict(self.gender),
                "aadhaarNumber": {
                    "text": self.aadhaar_number.formatted if self.aadhaar_number else "",
                    "confidence": (
                        self.aadhaar_number_confidence.value
                        if self.aadhaar_number_confidence
                        else 0.0
                    ),
                },
                "DOB": self._field_to_dict(self.date_of_birth),
                "issueDate": self._field_to_dict(self.issue_date),
                "vid": self._field_to_dict(self.vid),
                "photo": {
                    "confidence": self.photo_confidence.value if self.photo_confidence else 0.0,
                },
            },
        }

    @staticmethod
    def _field_to_dict(field: Optional[ExtractedField]) -> dict:
        """Convert ExtractedField to dictionary."""
        if field is None:
            return {"text": "", "confidence": 0.0}
        return {"text": field.text, "confidence": field.confidence.value}


@dataclass(slots=True)
class AadhaarBackEntity:
    """Entity representing extracted Aadhaar back side data."""

    aadhaar_number: Optional[AadhaarNumber] = None
    aadhaar_number_confidence: Optional[Confidence] = None
    address: Optional[Address] = None
    address_confidence: Optional[Confidence] = None
    vid: Optional[ExtractedField] = None
    overall_confidence: Optional[Confidence] = None
    is_validated: bool = False

    def to_dict(self) -> dict:
        """Convert entity to dictionary for API response."""
        return {
            "idType": "AADHAAR_BACK",
            "confidence": self.overall_confidence.value if self.overall_confidence else 0.0,
            "validated": self.is_validated,
            "details": {
                "aadhaarNumber": {
                    "text": self.aadhaar_number.formatted if self.aadhaar_number else "",
                    "confidence": (
                        self.aadhaar_number_confidence.value
                        if self.aadhaar_number_confidence
                        else 0.0
                    ),
                },
                "address": {
                    "text": self.address.full_address if self.address else "",
                    "confidence": (
                        self.address_confidence.value if self.address_confidence else 0.0
                    ),
                    "components": self._address_components(),
                },
                "vid": AadhaarFrontEntity._field_to_dict(self.vid),
            },
        }

    def _address_components(self) -> dict:
        """Extract address components for response."""
        if not self.address:
            return {}
        return {
            "careOf": self.address.care_of or "",
            "house": self.address.house or "",
            "street": self.address.street or "",
            "landmark": self.address.landmark or "",
            "locality": self.address.locality or "",
            "vtc": self.address.vtc or "",
            "subDistrict": self.address.sub_district or "",
            "district": self.address.district or "",
            "state": self.address.state or "",
            "pincode": str(self.address.pincode) if self.address.pincode else "",
            "postOffice": self.address.post_office or "",
            "country": self.address.country,
        }
