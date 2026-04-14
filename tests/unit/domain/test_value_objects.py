"""Unit tests for domain value objects."""

import pytest

from kyc_api.domain.value_objects import (
    AadhaarNumber,
    AadhaarValidationError,
    Address,
    Confidence,
    ConfidenceValidationError,
    PANNumber,
    PANValidationError,
    Pincode,
)


class TestAadhaarNumber:
    """Tests for AadhaarNumber value object."""

    def test_valid_aadhaar_number(self) -> None:
        """Test valid Aadhaar number creation."""
        # Known valid Aadhaar with correct Verhoeff checksum
        aadhaar = AadhaarNumber("499118665246")
        assert aadhaar.value == "499118665246"

    def test_valid_aadhaar_with_spaces(self) -> None:
        """Test Aadhaar number with spaces is normalized."""
        aadhaar = AadhaarNumber("4991 1866 5246")
        assert aadhaar.value == "499118665246"

    def test_formatted_output(self) -> None:
        """Test formatted Aadhaar output."""
        aadhaar = AadhaarNumber("499118665246")
        assert aadhaar.formatted == "4991 1866 5246"

    def test_masked_output(self) -> None:
        """Test masked Aadhaar output."""
        aadhaar = AadhaarNumber("499118665246")
        assert aadhaar.masked == "XXXX XXXX 5246"

    def test_invalid_length(self) -> None:
        """Test Aadhaar with wrong length raises error."""
        with pytest.raises(AadhaarValidationError, match="12 digits"):
            AadhaarNumber("12345")

    def test_starts_with_zero(self) -> None:
        """Test Aadhaar starting with 0 raises error."""
        with pytest.raises(AadhaarValidationError, match="cannot start with 0 or 1"):
            AadhaarNumber("012345678901")

    def test_starts_with_one(self) -> None:
        """Test Aadhaar starting with 1 raises error."""
        with pytest.raises(AadhaarValidationError, match="cannot start with 0 or 1"):
            AadhaarNumber("112345678901")

    def test_invalid_checksum(self) -> None:
        """Test Aadhaar with invalid checksum raises error."""
        with pytest.raises(AadhaarValidationError, match="checksum"):
            AadhaarNumber("234567890123")

    def test_is_valid_helper(self) -> None:
        """Test is_valid class method."""
        assert AadhaarNumber.is_valid("499118665246") is True
        assert AadhaarNumber.is_valid("123456789012") is False


class TestPANNumber:
    """Tests for PANNumber value object."""

    def test_valid_pan_individual(self) -> None:
        """Test valid individual PAN number."""
        pan = PANNumber("ABCPD1234E")
        assert pan.value == "ABCPD1234E"
        assert pan.holder_type == "Individual/Person"

    def test_valid_pan_company(self) -> None:
        """Test valid company PAN number."""
        pan = PANNumber("ABCCD1234E")
        assert pan.holder_type == "Company"

    def test_pan_lowercase_normalized(self) -> None:
        """Test lowercase PAN is normalized to uppercase."""
        pan = PANNumber("abcpd1234e")
        assert pan.value == "ABCPD1234E"

    def test_masked_output(self) -> None:
        """Test masked PAN output."""
        pan = PANNumber("ABCPD1234E")
        assert pan.masked == "XXXXX1234X"

    def test_invalid_format(self) -> None:
        """Test invalid PAN format raises error."""
        with pytest.raises(PANValidationError, match="Invalid PAN format"):
            PANNumber("INVALID123")

    def test_invalid_length(self) -> None:
        """Test PAN with wrong length raises error."""
        with pytest.raises(PANValidationError, match="10 characters"):
            PANNumber("ABC")


class TestPincode:
    """Tests for Pincode value object."""

    def test_valid_pincode(self) -> None:
        """Test valid pincode creation."""
        pincode = Pincode("110001")
        assert pincode.value == "110001"

    def test_invalid_pincode_starts_with_zero(self) -> None:
        """Test pincode starting with 0 raises error."""
        with pytest.raises(Exception):
            Pincode("012345")


class TestConfidence:
    """Tests for Confidence value object."""

    def test_valid_confidence(self) -> None:
        """Test valid confidence creation."""
        conf = Confidence(0.85)
        assert conf.value == 0.85
        assert conf.percentage == 85.0

    def test_confidence_levels(self) -> None:
        """Test confidence level checks."""
        high = Confidence(0.9)
        medium = Confidence(0.6)
        low = Confidence(0.3)

        assert high.is_high is True
        assert medium.is_medium is True
        assert low.is_low is True

    def test_invalid_confidence_too_high(self) -> None:
        """Test confidence > 1.0 raises error."""
        with pytest.raises(ConfidenceValidationError):
            Confidence(1.5)

    def test_invalid_confidence_negative(self) -> None:
        """Test negative confidence raises error."""
        with pytest.raises(ConfidenceValidationError):
            Confidence(-0.1)
