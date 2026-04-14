"""Image loading utility.

Provides a single function to load image bytes from various sources.

Requirements: 5.4 - Image source detection utility in infrastructure layer.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from enum import Enum

import requests


class ImageSourceType(Enum):
    """Type of image source.
    
    Requirements: 5.4 - Image source detection utility.
    """

    BASE64 = "base64"
    URL = "url"
    FILE_PATH = "file_path"


@dataclass(frozen=True, slots=True)
class ImageInput:
    """Image input that can be base64, URL, or file path.
    
    Requirements: 5.4 - Image source detection utility.
    """

    value: str
    source_type: ImageSourceType

    @classmethod
    def from_base64(cls, data: str) -> "ImageInput":
        """Create from base64 encoded string."""
        return cls(value=data, source_type=ImageSourceType.BASE64)

    @classmethod
    def from_url(cls, url: str) -> "ImageInput":
        """Create from URL."""
        return cls(value=url, source_type=ImageSourceType.URL)

    @classmethod
    def from_file_path(cls, path: str) -> "ImageInput":
        """Create from file path."""
        return cls(value=path, source_type=ImageSourceType.FILE_PATH)


def detect_image_source(image_data: str) -> ImageSourceType:
    """Detect whether image data is base64 or URL.
    
    Requirements: 5.4 - Image source detection utility.
    
    Args:
        image_data: Image data string (base64 or URL)
        
    Returns:
        ImageSourceType indicating the source type
    """
    if image_data.startswith(("http://", "https://")):
        return ImageSourceType.URL
    return ImageSourceType.BASE64


class ImageLoadError(Exception):
    """Raised when image loading fails."""
    
    def __init__(self, message: str, source_type: str, cause: Exception | None = None):
        self.message = message
        self.source_type = source_type
        self.cause = cause
        super().__init__(message)


def load_image_bytes(image_input: ImageInput) -> bytes:
    """Load image bytes from ImageInput.
    
    Args:
        image_input: ImageInput with source type and value
        
    Returns:
        Raw image bytes
        
    Raises:
        ImageLoadError: If image loading fails
        ValueError: If source type is unsupported
    """
    match image_input.source_type:
        case ImageSourceType.BASE64:
            return _load_from_base64(image_input.value)
        case ImageSourceType.URL:
            return _load_from_url(image_input.value)
        case ImageSourceType.FILE_PATH:
            return _load_from_file(image_input.value)
        case _:
            raise ValueError(f"Unsupported image source type: {image_input.source_type}")


def _load_from_base64(data: str) -> bytes:
    """Load image from base64 encoded string."""
    try:
        # Handle data URI format (e.g., "data:image/jpeg;base64,...")
        if data.startswith("data:"):
            data = data.split(",", 1)[1]
        return base64.b64decode(data)
    except Exception as e:
        raise ImageLoadError(
            message="Invalid base64 image data",
            source_type="base64",
            cause=e,
        )


def _load_from_url(url: str) -> bytes:
    """Load image from URL using requests library."""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.content
    except requests.exceptions.HTTPError as e:
        status_code = e.response.status_code if e.response is not None else 0
        match status_code:
            case 404:
                msg = f"Image not found at URL: {url}"
            case 403:
                msg = f"Access denied to image URL: {url}"
            case 401:
                msg = f"Authentication required for image URL: {url}"
            case _:
                msg = f"HTTP error {status_code} fetching image from URL: {url}"
        raise ImageLoadError(message=msg, source_type="url", cause=e)
    except requests.exceptions.ConnectionError as e:
        raise ImageLoadError(
            message=f"Failed to connect to image URL: {url}",
            source_type="url",
            cause=e,
        )
    except requests.exceptions.Timeout as e:
        raise ImageLoadError(
            message=f"Timeout fetching image from URL: {url}",
            source_type="url",
            cause=e,
        )
    except Exception as e:
        raise ImageLoadError(
            message=f"Failed to load image from URL: {url}",
            source_type="url",
            cause=e,
        )


def _load_from_file(path: str) -> bytes:
    """Load image from file path."""
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError as e:
        raise ImageLoadError(
            message=f"Image file not found: {path}",
            source_type="file",
            cause=e,
        )
    except PermissionError as e:
        raise ImageLoadError(
            message=f"Permission denied reading image file: {path}",
            source_type="file",
            cause=e,
        )
    except Exception as e:
        raise ImageLoadError(
            message=f"Failed to read image file: {path}",
            source_type="file",
            cause=e,
        )
