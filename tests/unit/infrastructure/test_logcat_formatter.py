"""Unit tests for logcat formatter.

Requirements: 4.1-4.9 - Logcat format validation.
"""

import logging
import re
from unittest.mock import patch

import pytest

from kyc_api.infrastructure.logging.logcat_formatter import (
    LogcatConfig,
    LogcatFormatter,
    get_logcat_formatter,
)
from kyc_api.infrastructure.logging.structured_logger import (
    correlation_id_var,
    request_id_var,
)


class TestLogcatConfig:
    """Tests for LogcatConfig dataclass."""

    def test_default_values(self):
        """Test default configuration values."""
        config = LogcatConfig()
        
        assert config.tag_width == 20
        assert config.context_width == 35
        assert config.include_pid is True
        assert config.include_tid is True
        assert config.level_chars["INFO"] == "I"
        assert config.level_chars["ERROR"] == "E"

    def test_custom_values(self):
        """Test custom configuration values."""
        config = LogcatConfig(
            tag_width=25,
            context_width=40,
            include_pid=False,
        )
        
        assert config.tag_width == 25
        assert config.context_width == 40
        assert config.include_pid is False


class TestLogcatFormatter:
    """Tests for LogcatFormatter class."""

    @pytest.fixture
    def formatter(self):
        """Create formatter instance."""
        return LogcatFormatter()

    @pytest.fixture
    def log_record(self):
        """Create a sample log record."""
        record = logging.LogRecord(
            name="kyc_api.use_cases.extract",
            level=logging.INFO,
            pathname="/src/kyc_api/use_cases/extract.py",
            lineno=42,
            msg="Processing image",
            args=(),
            exc_info=None,
        )
        return record

    def test_format_contains_timestamp(self, formatter, log_record):
        """Requirement 4.2: Timestamp with millisecond precision."""
        output = formatter.format(log_record)
        
        # Check timestamp format: YYYY-MM-DD HH:MM:SS.mmm
        timestamp_pattern = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}"
        assert re.match(timestamp_pattern, output)

    def test_format_contains_pid_tid(self, formatter, log_record):
        """Requirement 4.3: PID and TID separated by hyphen."""
        output = formatter.format(log_record)
        
        # Check PID-TID format
        pid_tid_pattern = r"\d+-\d+"
        assert re.search(pid_tid_pattern, output)

    def test_format_contains_level_char(self, formatter, log_record):
        """Requirement 4.6: Single character level."""
        output = formatter.format(log_record)
        
        # INFO should be "I"
        assert " I  " in output

    def test_format_error_level(self, formatter):
        """Test ERROR level formatting."""
        record = logging.LogRecord(
            name="test",
            level=logging.ERROR,
            pathname="test.py",
            lineno=1,
            msg="Error occurred",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        
        assert " E  " in output

    def test_format_warning_level(self, formatter):
        """Test WARNING level formatting."""
        record = logging.LogRecord(
            name="test",
            level=logging.WARNING,
            pathname="test.py",
            lineno=1,
            msg="Warning message",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        
        assert " W  " in output

    def test_format_contains_message(self, formatter, log_record):
        """Requirement 4.7: Message included in output."""
        output = formatter.format(log_record)
        
        assert "Processing image" in output

    def test_format_with_request_id(self, formatter, log_record):
        """Test message includes request ID prefix."""
        token = request_id_var.set("abc12345-test-request")
        try:
            output = formatter.format(log_record)
            assert "req:[abc12345]" in output
        finally:
            request_id_var.reset(token)

    def test_format_with_correlation_id(self, formatter, log_record):
        """Test message includes correlation ID when no request ID."""
        token = correlation_id_var.set("corr12345-test")
        try:
            output = formatter.format(log_record)
            assert "corr:[corr1234]" in output
        finally:
            correlation_id_var.reset(token)

    def test_tag_truncation(self):
        """Requirement 4.4: Tag truncated to fixed width."""
        config = LogcatConfig(tag_width=8)
        formatter = LogcatFormatter(config)
        
        record = logging.LogRecord(
            name="very.long.logger.name.verylongcomponent",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Test",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        
        # Tag should be truncated with ellipsis (7 chars + ellipsis = 8)
        assert "verylo…" in output or "verylon…" in output

    def test_context_from_pathname(self, formatter):
        """Requirement 4.5: Context from module path."""
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="/app/src/kyc_api/application/use_cases/extract.py",
            lineno=1,
            msg="Test",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        
        # Should contain dotted path
        assert "kyc_api" in output or "application" in output

    def test_full_format_regex(self, formatter, log_record):
        """Requirement 4.1: Full format matches expected pattern."""
        output = formatter.format(log_record)
        
        # Pattern: TIMESTAMP PID-TID TAG CONTEXT LEVEL MESSAGE
        pattern = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} \d+-\d+\s+\S+\s+\S+\s+[DIWEC]\s+.+"
        assert re.match(pattern, output), f"Output doesn't match pattern: {output}"


class TestGetLogcatFormatter:
    """Tests for get_logcat_formatter factory function."""

    def test_default_config(self):
        """Test factory with default config."""
        formatter = get_logcat_formatter()
        
        assert isinstance(formatter, LogcatFormatter)
        assert formatter.config.tag_width == 20
        assert formatter.config.context_width == 35

    def test_custom_widths(self):
        """Test factory with custom widths."""
        formatter = get_logcat_formatter(tag_width=25, context_width=40)
        
        assert formatter.config.tag_width == 25
        assert formatter.config.context_width == 40
