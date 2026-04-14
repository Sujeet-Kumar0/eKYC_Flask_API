"""Input sanitization utilities for security.

Implements validation and sanitization for:
- String inputs (SQL injection, XSS, path traversal protection)
- Image inputs (format validation, size limits)
- URL inputs (scheme validation, domain restrictions)

Requirement 14.2: Validate and sanitize all input data.
"""

from __future__ import annotations

import base64
import logging
import re
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


@dataclass
class SanitizationResult:
    """Result of input sanitization."""
    
    is_safe: bool
    sanitized_value: Optional[str]
    threat_detected: Optional[str] = None
    
    def __bool__(self) -> bool:
        return self.is_safe


@dataclass
class ImageValidationResult:
    """Result of image validation."""
    
    is_valid: bool
    image_data: Optional[bytes] = None
    format: Optional[str] = None
    size_bytes: int = 0
    error: Optional[str] = None
    
    def __bool__(self) -> bool:
        return self.is_valid


class InputSanitizer:
    """Sanitizes and validates user input.
    
    Provides protection against:
    - SQL injection attacks
    - Cross-site scripting (XSS)
    - Path traversal attacks
    - Invalid image formats
    - Oversized inputs
    
    Requirement 14.2: Validate and sanitize all input data.
    """
    
    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER|TRUNCATE|EXEC|EXECUTE)\b)",
        r"(--|;|'|\"|\bOR\b|\bAND\b)\s*.*=",
        r"(\bOR\b|\bAND\b)\s+\d+\s*=\s*\d+",
        r"'\s*(OR|AND)\s+'",
    ]
    
    # XSS patterns
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript\s*:",
        r"on\w+\s*=",
        r"<iframe[^>]*>",
        r"<object[^>]*>",
        r"<embed[^>]*>",
        r"expression\s*\(",
    ]
    
    # Path traversal patterns
    PATH_TRAVERSAL_PATTERNS = [
        r"\.\./",
        r"\.\.\\",
        r"%2e%2e[/\\]",
        r"%252e%252e",
        r"\.\.%00",
    ]
    
    # Image magic bytes
    IMAGE_SIGNATURES = {
        b"\xff\xd8\xff": "jpeg",
        b"\x89PNG\r\n\x1a\n": "png",
        b"GIF87a": "gif",
        b"GIF89a": "gif",
        b"RIFF": "webp",  # WebP starts with RIFF
        b"BM": "bmp",
    }
    
    # Default limits
    DEFAULT_MAX_IMAGE_SIZE_MB = 15
    DEFAULT_MAX_STRING_LENGTH = 10000
    
    def __init__(
        self,
        max_image_size_mb: float = DEFAULT_MAX_IMAGE_SIZE_MB,
        max_string_length: int = DEFAULT_MAX_STRING_LENGTH,
        allowed_image_formats: Optional[list[str]] = None,
    ):
        """Initialize sanitizer with configuration.
        
        Args:
            max_image_size_mb: Maximum allowed image size in MB
            max_string_length: Maximum allowed string length
            allowed_image_formats: List of allowed image formats (default: jpeg, png, gif)
        """
        self.max_image_size_bytes = int(max_image_size_mb * 1024 * 1024)
        self.max_string_length = max_string_length
        self.allowed_image_formats = allowed_image_formats or ["jpeg", "png", "gif", "webp"]
    
    def sanitize_string(self, value: str) -> SanitizationResult:
        """Sanitize a string input.
        
        Checks for SQL injection, XSS, and path traversal patterns.
        HTML-encodes special characters in safe strings.
        
        Args:
            value: String to sanitize
            
        Returns:
            SanitizationResult with safety status and sanitized value
        """
        if not value:
            return SanitizationResult(is_safe=True, sanitized_value=value)
        
        # Check length
        if len(value) > self.max_string_length:
            return SanitizationResult(
                is_safe=False,
                sanitized_value=None,
                threat_detected=f"String exceeds maximum length of {self.max_string_length}",
            )
        
        # Check for SQL injection
        for pattern in self.SQL_INJECTION_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                logger.warning(
                    "SQL injection pattern detected",
                    extra={"pattern": pattern, "value_preview": value[:50]},
                )
                return SanitizationResult(
                    is_safe=False,
                    sanitized_value=None,
                    threat_detected="SQL injection pattern detected",
                )
        
        # Check for XSS
        for pattern in self.XSS_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                logger.warning(
                    "XSS pattern detected",
                    extra={"pattern": pattern, "value_preview": value[:50]},
                )
                return SanitizationResult(
                    is_safe=False,
                    sanitized_value=None,
                    threat_detected="XSS pattern detected",
                )
        
        # Check for path traversal
        for pattern in self.PATH_TRAVERSAL_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                logger.warning(
                    "Path traversal pattern detected",
                    extra={"pattern": pattern, "value_preview": value[:50]},
                )
                return SanitizationResult(
                    is_safe=False,
                    sanitized_value=None,
                    threat_detected="Path traversal pattern detected",
                )
        
        # HTML encode special characters
        sanitized = self._html_encode(value)
        
        return SanitizationResult(is_safe=True, sanitized_value=sanitized)
    
    def _html_encode(self, value: str) -> str:
        """HTML encode special characters."""
        return (
            value
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#x27;")
        )


    def validate_base64_image(self, value: str) -> ImageValidationResult:
        """Validate and decode a base64 image.
        
        Checks:
        - Valid base64 encoding
        - Valid image magic bytes
        - Allowed image format
        - Size within limits
        
        Args:
            value: Base64 encoded image string
            
        Returns:
            ImageValidationResult with validation status and decoded data
        """
        if not value:
            return ImageValidationResult(
                is_valid=False,
                error="Empty image data",
            )
        
        # Remove data URL prefix if present
        image_data = value
        if value.startswith("data:"):
            try:
                _, image_data = value.split(",", 1)
            except ValueError:
                return ImageValidationResult(
                    is_valid=False,
                    error="Invalid data URL format",
                )
        
        # Decode base64
        try:
            decoded = base64.b64decode(image_data, validate=True)
        except Exception as e:
            logger.warning(f"Invalid base64 encoding: {e}")
            return ImageValidationResult(
                is_valid=False,
                error="Invalid base64 encoding",
            )
        
        # Check size
        if len(decoded) > self.max_image_size_bytes:
            return ImageValidationResult(
                is_valid=False,
                size_bytes=len(decoded),
                error=f"Image exceeds maximum size of {self.max_image_size_bytes / (1024*1024):.1f}MB",
            )
        
        # Validate image format
        image_format = self._detect_image_format(decoded)
        if not image_format:
            return ImageValidationResult(
                is_valid=False,
                size_bytes=len(decoded),
                error="Invalid or unsupported image format",
            )
        
        if image_format not in self.allowed_image_formats:
            return ImageValidationResult(
                is_valid=False,
                format=image_format,
                size_bytes=len(decoded),
                error=f"Image format '{image_format}' not allowed",
            )
        
        return ImageValidationResult(
            is_valid=True,
            image_data=decoded,
            format=image_format,
            size_bytes=len(decoded),
        )
    
    def validate_image_url(self, url: str) -> SanitizationResult:
        """Validate an image URL.
        
        Checks:
        - Valid URL format
        - Allowed scheme (http, https)
        - No localhost or private IP addresses
        
        Args:
            url: URL string to validate
            
        Returns:
            SanitizationResult with validation status
        """
        if not url:
            return SanitizationResult(
                is_safe=False,
                sanitized_value=None,
                threat_detected="Empty URL",
            )
        
        # Parse URL
        try:
            parsed = urlparse(url)
        except Exception:
            return SanitizationResult(
                is_safe=False,
                sanitized_value=None,
                threat_detected="Invalid URL format",
            )
        
        # Check scheme
        if parsed.scheme not in ("http", "https"):
            return SanitizationResult(
                is_safe=False,
                sanitized_value=None,
                threat_detected=f"Invalid URL scheme: {parsed.scheme}",
            )
        
        # Check for localhost/private IPs (SSRF protection)
        hostname = parsed.hostname or ""
        if self._is_private_host(hostname):
            logger.warning(
                "SSRF attempt detected",
                extra={"hostname": hostname},
            )
            return SanitizationResult(
                is_safe=False,
                sanitized_value=None,
                threat_detected="Private/localhost URLs not allowed",
            )
        
        return SanitizationResult(is_safe=True, sanitized_value=url)
    
    def _detect_image_format(self, data: bytes) -> Optional[str]:
        """Detect image format from magic bytes."""
        for signature, format_name in self.IMAGE_SIGNATURES.items():
            if data.startswith(signature):
                # Special handling for WebP (RIFF....WEBP)
                if signature == b"RIFF" and len(data) >= 12:
                    if data[8:12] == b"WEBP":
                        return "webp"
                    continue
                return format_name
        return None
    
    def _is_private_host(self, hostname: str) -> bool:
        """Check if hostname is localhost or private IP."""
        hostname_lower = hostname.lower()
        
        # Localhost variations
        if hostname_lower in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
            return True
        
        # Private IP ranges
        private_patterns = [
            r"^10\.",
            r"^172\.(1[6-9]|2[0-9]|3[0-1])\.",
            r"^192\.168\.",
            r"^169\.254\.",
            r"^fc00:",
            r"^fe80:",
        ]
        
        for pattern in private_patterns:
            if re.match(pattern, hostname_lower):
                return True
        
        return False


# Convenience functions for common use cases
_default_sanitizer: Optional[InputSanitizer] = None


def _get_sanitizer() -> InputSanitizer:
    """Get or create default sanitizer instance."""
    global _default_sanitizer
    if _default_sanitizer is None:
        _default_sanitizer = InputSanitizer()
    return _default_sanitizer


def sanitize_string(value: str) -> SanitizationResult:
    """Sanitize a string input using default sanitizer."""
    return _get_sanitizer().sanitize_string(value)


def validate_base64_image(value: str) -> ImageValidationResult:
    """Validate a base64 image using default sanitizer."""
    return _get_sanitizer().validate_base64_image(value)


def validate_image_url(url: str) -> SanitizationResult:
    """Validate an image URL using default sanitizer."""
    return _get_sanitizer().validate_image_url(url)
