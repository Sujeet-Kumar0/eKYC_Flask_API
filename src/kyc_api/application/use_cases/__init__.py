"""Application layer use cases.

Requirements: 4.1, 4.2 - Application layer orchestration.
"""

from kyc_api.application.use_cases.extract_aadhaar_back import (
    ExtractAadhaarBackResult,
    ExtractAadhaarBackUseCase,
)
from kyc_api.application.use_cases.extract_aadhaar_front import (
    ExtractAadhaarFrontResult,
    ExtractAadhaarFrontUseCase,
)
from kyc_api.application.use_cases.extract_pan import (
    ExtractPANResult,
    ExtractPANUseCase,
)
from kyc_api.application.use_cases.mask_aadhaar import (
    MaskAadhaarResult,
    MaskAadhaarUseCase,
)
from kyc_api.application.use_cases.match_faces import (
    MatchFacesResult,
    MatchFacesUseCase,
)

__all__ = [
    # Aadhaar Front
    "ExtractAadhaarFrontUseCase",
    "ExtractAadhaarFrontResult",
    # Aadhaar Back
    "ExtractAadhaarBackUseCase",
    "ExtractAadhaarBackResult",
    # PAN
    "ExtractPANUseCase",
    "ExtractPANResult",
    # Face Matching
    "MatchFacesUseCase",
    "MatchFacesResult",
    # Aadhaar Masking
    "MaskAadhaarUseCase",
    "MaskAadhaarResult",
]
