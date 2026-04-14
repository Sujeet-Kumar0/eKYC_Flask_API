"""Unit tests for image_loader module."""

from __future__ import annotations

import base64
from unittest.mock import MagicMock, patch

import pytest
import requests

from kyc_api.application.utils.image_loader import (
    ImageInput,
    ImageLoadError,
    _load_from_base64,
    _load_from_file,
    _load_from_url,
    load_image_bytes,
)


class TestLoadFromBase64:
    """Tests for _load_from_base64 function."""

    def test_valid_base64(self, sample_image_bytes: bytes) -> None:
        """Should decode valid base64 string."""
        encoded = base64.b64encode(sample_image_bytes).decode()
        result = _load_from_base64(encoded)
        assert result == sample_image_bytes

    def test_data_uri_format(self, sample_image_bytes: bytes) -> None:
        """Should handle data URI format with prefix."""
        encoded = base64.b64encode(sample_image_bytes).decode()
        data_uri = f"data:image/png;base64,{encoded}"
        result = _load_from_base64(data_uri)
        assert result == sample_image_bytes

    def test_invalid_base64_raises_error(self) -> None:
        """Should raise ImageLoadError for invalid base64."""
        with pytest.raises(ImageLoadError) as exc_info:
            _load_from_base64("not-valid-base64!!!")
        assert exc_info.value.source_type == "base64"
        assert "Invalid base64" in exc_info.value.message


class TestLoadFromUrl:
    """Tests for _load_from_url function."""

    def test_successful_url_fetch(self, sample_image_bytes: bytes) -> None:
        """Should fetch image from URL successfully."""
        mock_response = MagicMock()
        mock_response.content = sample_image_bytes
        mock_response.raise_for_status = MagicMock()

        with patch("requests.get", return_value=mock_response) as mock_get:
            result = _load_from_url("https://example.com/image.jpg")
            assert result == sample_image_bytes
            mock_get.assert_called_once_with(
                "https://example.com/image.jpg", timeout=30
            )

    def test_url_with_query_params(self, sample_image_bytes: bytes) -> None:
        """Should handle URLs with query parameters (CDN URLs)."""
        mock_response = MagicMock()
        mock_response.content = sample_image_bytes
        mock_response.raise_for_status = MagicMock()

        url = "https://cdn.example.com/image.jpg?fit=800&ssl=1"
        with patch("requests.get", return_value=mock_response):
            result = _load_from_url(url)
            assert result == sample_image_bytes

    def test_404_error(self) -> None:
        """Should raise ImageLoadError with proper message for 404."""
        mock_response = MagicMock()
        mock_response.status_code = 404
        error = requests.exceptions.HTTPError(response=mock_response)

        with patch("requests.get") as mock_get:
            mock_get.return_value.raise_for_status.side_effect = error
            mock_get.return_value.status_code = 404

            with pytest.raises(ImageLoadError) as exc_info:
                _load_from_url("https://example.com/notfound.jpg")

            assert exc_info.value.source_type == "url"
            assert "not found" in exc_info.value.message.lower()

    def test_403_error(self) -> None:
        """Should raise ImageLoadError with proper message for 403."""
        mock_response = MagicMock()
        mock_response.status_code = 403
        error = requests.exceptions.HTTPError(response=mock_response)

        with patch("requests.get") as mock_get:
            mock_get.return_value.raise_for_status.side_effect = error
            mock_get.return_value.status_code = 403

            with pytest.raises(ImageLoadError) as exc_info:
                _load_from_url("https://example.com/forbidden.jpg")

            assert "denied" in exc_info.value.message.lower()

    def test_connection_error(self) -> None:
        """Should raise ImageLoadError for connection failures."""
        with patch("requests.get") as mock_get:
            mock_get.side_effect = requests.exceptions.ConnectionError()

            with pytest.raises(ImageLoadError) as exc_info:
                _load_from_url("https://unreachable.example.com/image.jpg")

            assert "connect" in exc_info.value.message.lower()

    def test_timeout_error(self) -> None:
        """Should raise ImageLoadError for timeout."""
        with patch("requests.get") as mock_get:
            mock_get.side_effect = requests.exceptions.Timeout()

            with pytest.raises(ImageLoadError) as exc_info:
                _load_from_url("https://slow.example.com/image.jpg")

            assert "timeout" in exc_info.value.message.lower()


class TestLoadFromFile:
    """Tests for _load_from_file function."""

    def test_successful_file_read(
        self, tmp_path: pytest.TempPathFactory, sample_image_bytes: bytes
    ) -> None:
        """Should read file successfully."""
        file_path = tmp_path / "test_image.png"
        file_path.write_bytes(sample_image_bytes)

        result = _load_from_file(str(file_path))
        assert result == sample_image_bytes

    def test_file_not_found(self) -> None:
        """Should raise ImageLoadError for missing file."""
        with pytest.raises(ImageLoadError) as exc_info:
            _load_from_file("/nonexistent/path/image.png")

        assert exc_info.value.source_type == "file"
        assert "not found" in exc_info.value.message.lower()


class TestLoadImageBytes:
    """Tests for load_image_bytes function."""

    def test_base64_source(self, sample_image_bytes: bytes) -> None:
        """Should load from base64 source."""
        encoded = base64.b64encode(sample_image_bytes).decode()
        image_input = ImageInput.from_base64(encoded)

        result = load_image_bytes(image_input)
        assert result == sample_image_bytes

    def test_url_source(self, sample_image_bytes: bytes) -> None:
        """Should load from URL source."""
        mock_response = MagicMock()
        mock_response.content = sample_image_bytes
        mock_response.raise_for_status = MagicMock()

        with patch("requests.get", return_value=mock_response):
            image_input = ImageInput.from_url("https://example.com/image.jpg")
            result = load_image_bytes(image_input)
            assert result == sample_image_bytes
