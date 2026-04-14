"""Aadhaar validation service.

Requirements: 4.1, 15.2 - Consolidated Aadhaar validation in domain layer.
"""

from __future__ import annotations

from kyc_api.domain.value_objects.aadhaar_number import (
    AadhaarNumber,
    AadhaarValidationError,
)


class AadhaarValidator:
    """Domain service for Aadhaar validation.

    Consolidates all Aadhaar validation logic (Requirement 15.2).
    """

    @staticmethod
    def validate_number(value: str) -> tuple[bool, str | None]:
        """Validate an Aadhaar number string.

        Returns:
            Tuple of (is_valid, error_message).
            error_message is None if valid.
        """
        try:
            AadhaarNumber(value=value)
            return True, None
        except AadhaarValidationError as e:
            return False, str(e)

    @staticmethod
    def is_valid_number(value: str) -> bool:
        """Check if Aadhaar number is valid."""
        return AadhaarNumber.is_valid(value)

    @staticmethod
    def parse_number(value: str) -> AadhaarNumber | None:
        """Parse and validate Aadhaar number, returning None if invalid."""
        try:
            return AadhaarNumber(value=value)
        except AadhaarValidationError:
            return None

    @staticmethod
    def mask_number(value: str) -> str:
        """Mask an Aadhaar number for display.

        Returns masked format even if number is invalid.
        """
        # Remove spaces
        clean = value.replace(" ", "")
        if len(clean) >= 4:
            return f"XXXX XXXX {clean[-4:]}"
        return "XXXX XXXX XXXX"
