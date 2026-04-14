"""Value objects - immutable domain primitives with validation."""

from kyc_api.domain.value_objects.aadhaar_number import (
    AadhaarNumber,
    AadhaarValidationError,
)
from kyc_api.domain.value_objects.address import (
    Address,
    AddressValidationError,
    Pincode,
)
from kyc_api.domain.value_objects.confidence import (
    Confidence,
    ConfidenceValidationError,
)
from kyc_api.domain.value_objects.pan_number import (
    PANNumber,
    PANValidationError,
)

__all__ = [
    "AadhaarNumber",
    "AadhaarValidationError",
    "Address",
    "AddressValidationError",
    "Confidence",
    "ConfidenceValidationError",
    "PANNumber",
    "PANValidationError",
    "Pincode",
]
