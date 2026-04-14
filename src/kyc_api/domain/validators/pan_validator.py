"""PAN validation service.

Requirements: 4.1 - Domain layer validation.
"""

from __future__ import annotations

from kyc_api.domain.value_objects.pan_number import PANNumber, PANValidationError


class PANValidator:
    """Domain service for PAN validation."""

    @staticmethod
    def validate_number(value: str) -> tuple[bool, str | None]:
        """Validate a PAN number string.

        Returns:
            Tuple of (is_valid, error_message).
            error_message is None if valid.
        """
        try:
            PANNumber(value=value)
            return True, None
        except PANValidationError as e:
            return False, str(e)

    @staticmethod
    def is_valid_number(value: str) -> bool:
        """Check if PAN number is valid."""
        return PANNumber.is_valid(value)

    @staticmethod
    def parse_number(value: str) -> PANNumber | None:
        """Parse and validate PAN number, returning None if invalid."""
        try:
            return PANNumber(value=value)
        except PANValidationError:
            return None

    @staticmethod
    def mask_number(value: str) -> str:
        """Mask a PAN number for display."""
        clean = value.upper().replace(" ", "")
        if len(clean) >= 10:
            return f"XXXXX{clean[5:9]}X"
        return "XXXXX9999X"
