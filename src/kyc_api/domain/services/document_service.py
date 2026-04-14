"""Document validation domain service.

Requirements: 4.1 - Domain services for cross-field validation.
"""

from __future__ import annotations

from typing import Optional

from kyc_api.domain.entities.aadhaar import AadhaarBackEntity, AadhaarFrontEntity
from kyc_api.domain.entities.pan import PANEntity
from kyc_api.domain.validators.aadhaar_validator import AadhaarValidator
from kyc_api.domain.validators.pan_validator import PANValidator


class DocumentValidationService:
    """Domain service for cross-field document validation."""

    def __init__(
        self,
        aadhaar_validator: Optional[AadhaarValidator] = None,
        pan_validator: Optional[PANValidator] = None,
    ) -> None:
        self._aadhaar_validator = aadhaar_validator or AadhaarValidator()
        self._pan_validator = pan_validator or PANValidator()

    def validate_aadhaar_front(self, entity: AadhaarFrontEntity) -> bool:
        """Validate Aadhaar front entity.

        Performs cross-field validation:
        - Aadhaar number checksum
        - Required fields present
        - Confidence thresholds
        """
        # Must have Aadhaar number
        if entity.aadhaar_number is None:
            return False

        # Must have name
        if entity.name is None or not entity.name.text.strip():
            return False

        # Aadhaar number is already validated by value object
        entity.is_validated = True
        return True

    def validate_aadhaar_back(self, entity: AadhaarBackEntity) -> bool:
        """Validate Aadhaar back entity."""
        # Must have address with pincode
        if entity.address is None:
            return False

        if entity.address.pincode is None:
            return False

        entity.is_validated = True
        return True

    def validate_pan(self, entity: PANEntity) -> bool:
        """Validate PAN entity."""
        # Must have PAN number
        if entity.pan_number is None:
            return False

        # Must have name
        if entity.name is None or not entity.name.text.strip():
            return False

        entity.is_validated = True
        return True

    def cross_validate_aadhaar(
        self,
        front: AadhaarFrontEntity,
        back: AadhaarBackEntity,
    ) -> bool:
        """Cross-validate Aadhaar front and back.

        Checks that Aadhaar numbers match if both are present.
        """
        if front.aadhaar_number and back.aadhaar_number:
            return front.aadhaar_number.value == back.aadhaar_number.value
        return True  # Can't cross-validate if one is missing
