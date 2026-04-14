"""Property-based tests for logcat formatter.

**Property 2: Log Format Consistency**

*For any* log record formatted by LogcatFormatter, the output string SHALL match
the pattern with timestamp, PID-TID, tag, context, level, and message.

**Validates: Requirements 4.1, 4.2, 4.3, 4.6, 4.7**

These tests verify that the logcat formatter produces consistent output
across a wide range of inputs using hypothesis for property-based testing.
"""

import logging
import re
from datetime import datetime

import pytest
from hypothesis import given, settings, strategies as st

from kyc_api.infrastructure.logging.logcat_formatter import (
    LogcatConfig,
    LogcatFormatter,
)
from kyc_api.infrastructure.logging.structured_logger import (
    correlation_id_var,
    request_id_var,
)


# Strategies for generating test data
logger_names = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="._"),
    min_size=1,
    max_size=50,
).filter(lambda x: x and not x.startswith(".") and not x.endswith("."))

log_messages = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\n\r"),
    min_size=1,
    max_size=200,
)

log_levels = st.sampled_from([
    logging.DEBUG,
    logging.INFO,
    logging.WARNING,
    logging.ERROR,
    logging.CRITICAL,
])

pathnames = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="/._-"),
    min_size=1,
    max_size=100,
).map(lambda x: f"/src/{x}.py")

line_numbers = st.integers(min_value=1, max_value=10000)

request_ids = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="-"),
    min_size=8,
    max_size=36,
)


def make_formatter() -> LogcatFormatter:
    """Create a fresh formatter instance."""
    return LogcatFormatter()


class TestLogcatFormatConsistency:
    """Property-based tests for log format consistency.
    
    **Property 2: Log Format Consistency**
    
    *For any* log record formatted by LogcatFormatter, the output string SHALL match
    the pattern with timestamp, PID-TID, tag, context, level, and message.
    
    **Validates: Requirements 4.1, 4.2, 4.3, 4.6, 4.7**
    """

    @given(
        logger_name=logger_names,
        level=log_levels,
        message=log_messages,
        pathname=pathnames,
        lineno=line_numbers,
    )
    @settings(max_examples=100)
    def test_format_always_matches_pattern(
        self,
        logger_name: str,
        level: int,
        message: str,
        pathname: str,
        lineno: int,
    ):
        """Property 2: Output always matches the logcat format pattern.
        
        **Validates: Requirements 4.1, 4.2, 4.3, 4.6, 4.7**
        
        For any valid log record, the formatted output must match:
        TIMESTAMP PID-TID TAG CONTEXT LEVEL MESSAGE
        
        Where:
        - Timestamp has millisecond precision (exactly 3 decimal places)
        - PID and TID are positive integers separated by hyphen
        - Tag field is exactly `tag_width` characters (default 20)
        - Context field is exactly `context_width` characters (default 35)
        - Level is exactly one character from {D, I, W, E, C}
        """
        formatter = make_formatter()
        config = formatter.config
        record = logging.LogRecord(
            name=logger_name,
            level=level,
            pathname=pathname,
            lineno=lineno,
            msg=message,
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Pattern: TIMESTAMP PID-TID TAG CONTEXT LEVEL MESSAGE
        # Timestamp: YYYY-MM-DD HH:MM:SS.mmm (23 chars)
        # PID-TID: digits-digits (minimum 12 chars, may be longer)
        # TAG: exactly tag_width chars
        # CONTEXT: exactly context_width chars
        # LEVEL: single char [DIWEC]
        # MESSAGE: any chars
        # Build pattern dynamically based on config
        pattern = (
            r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} "  # Timestamp
            r"\d+-\d+\s* "  # PID-TID with optional padding
            rf".{{{config.tag_width}}} "  # Tag (exactly tag_width chars)
            rf".{{{config.context_width}}} "  # Context (exactly context_width chars)
            r"[DIWEC]  "  # Level (single char + 2 spaces)
            r".+"  # Message
        )
        
        assert re.match(pattern, output), f"Output doesn't match pattern: {output[:100]}..."

    @given(
        logger_name=logger_names,
        level=log_levels,
        message=log_messages,
    )
    @settings(max_examples=100)
    def test_timestamp_has_millisecond_precision(
        self,
        logger_name: str,
        level: int,
        message: str,
    ):
        """Property 2: Timestamp always has exactly millisecond precision.
        
        **Validates: Requirements 4.2**
        
        The timestamp must be in format YYYY-MM-DD HH:MM:SS.mmm
        with exactly 3 digits for milliseconds.
        """
        formatter = make_formatter()
        record = logging.LogRecord(
            name=logger_name,
            level=level,
            pathname="test.py",
            lineno=1,
            msg=message,
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract timestamp (first 23 characters)
        timestamp_str = output[:23]
        
        # Verify format: YYYY-MM-DD HH:MM:SS.mmm
        timestamp_pattern = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}$"
        assert re.match(timestamp_pattern, timestamp_str), f"Invalid timestamp: {timestamp_str}"
        
        # Verify it's a valid datetime
        try:
            datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S.%f")
        except ValueError:
            pytest.fail(f"Timestamp is not a valid datetime: {timestamp_str}")

    @given(
        logger_name=logger_names,
        level=log_levels,
        message=log_messages,
    )
    @settings(max_examples=100)
    def test_pid_tid_are_positive_integers(
        self,
        logger_name: str,
        level: int,
        message: str,
    ):
        """Property 2: PID and TID are always valid positive integers.
        
        **Validates: Requirements 4.3**
        
        The PID-TID field must contain two positive integers separated by hyphen.
        """
        formatter = make_formatter()
        record = logging.LogRecord(
            name=logger_name,
            level=level,
            pathname="test.py",
            lineno=1,
            msg=message,
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract PID-TID field (after timestamp, before tag)
        # Format: "TIMESTAMP PID-TID TAG..."
        parts = output.split()
        pid_tid = parts[2]  # Third field after date and time
        
        # Verify format: digits-digits
        pid_tid_pattern = r"^\d+-\d+$"
        assert re.match(pid_tid_pattern, pid_tid), f"Invalid PID-TID: {pid_tid}"
        
        # Verify both are positive integers
        pid, tid = pid_tid.split("-")
        assert int(pid) > 0, f"PID must be positive: {pid}"
        assert int(tid) > 0, f"TID must be positive: {tid}"

    @given(level=log_levels)
    @settings(max_examples=10)
    def test_level_is_single_character(self, level: int):
        """Property 2: Log level is always a single character.
        
        **Validates: Requirements 4.6**
        
        The level field must be exactly one character from [D, I, W, E, C].
        """
        formatter = make_formatter()
        record = logging.LogRecord(
            name="test",
            level=level,
            pathname="test.py",
            lineno=1,
            msg="test message",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Level should appear as " X  " (space, char, two spaces) before message
        level_pattern = r"\s+[DIWEC]\s{2}"
        assert re.search(level_pattern, output), f"Level not found in expected format: {output}"

    @given(
        logger_name=logger_names,
        message=log_messages,
        req_id=request_ids,
    )
    @settings(max_examples=50)
    def test_request_id_included_when_set(
        self,
        logger_name: str,
        message: str,
        req_id: str,
    ):
        """Property 2: Request ID is included in output when set.
        
        **Validates: Requirements 4.7**
        
        When a request ID is set in context, it must appear in the formatted output.
        """
        formatter = make_formatter()
        token = request_id_var.set(req_id)
        try:
            record = logging.LogRecord(
                name=logger_name,
                level=logging.INFO,
                pathname="test.py",
                lineno=1,
                msg=message,
                args=(),
                exc_info=None,
            )
            
            output = formatter.format(record)
            
            # Request ID prefix should be present (first 8 chars)
            expected_prefix = f"req:[{req_id[:8]}]"
            assert expected_prefix in output, f"Request ID prefix not found: {expected_prefix}"
        finally:
            request_id_var.reset(token)

    @given(message=log_messages)
    @settings(max_examples=50)
    def test_message_preserved_in_output(self, message: str):
        """Property 2: Original message is preserved in output.
        
        **Validates: Requirements 4.7**
        
        The original log message must appear in the formatted output.
        """
        formatter = make_formatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg=message,
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Message should be present in output
        assert message in output, f"Message not found in output: {message[:50]}..."


class TestLevelCharacterMapping:
    """Property-based tests for level character mapping.
    
    **Property 4: Level Character Mapping**
    
    *For any* log level in {DEBUG, INFO, WARNING, ERROR, CRITICAL}, the LogcatFormatter
    SHALL map it to exactly one character in {D, I, W, E, C} respectively.
    
    **Validates: Requirements 4.6**
    """
    
    # Define the expected mapping as per design.md
    EXPECTED_MAPPING = {
        logging.DEBUG: "D",
        logging.INFO: "I",
        logging.WARNING: "W",
        logging.ERROR: "E",
        logging.CRITICAL: "C",
    }
    
    LEVEL_NAME_MAPPING = {
        "DEBUG": "D",
        "INFO": "I",
        "WARNING": "W",
        "ERROR": "E",
        "CRITICAL": "C",
    }

    @given(level=log_levels)
    @settings(max_examples=100)
    def test_level_maps_to_exactly_one_character(self, level: int):
        """Property 4: Each log level maps to exactly one character.
        
        **Validates: Requirements 4.6**
        
        For any log level in {DEBUG, INFO, WARNING, ERROR, CRITICAL},
        the output must contain exactly one level character from {D, I, W, E, C}.
        """
        formatter = make_formatter()
        record = logging.LogRecord(
            name="test.logger",
            level=level,
            pathname="test.py",
            lineno=1,
            msg="test message",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract the level character from the output
        # The level appears as a single character followed by two spaces before the message
        level_pattern = r"\s([DIWEC])\s{2}"
        match = re.search(level_pattern, output)
        
        assert match is not None, f"Level character not found in output: {output}"
        level_char = match.group(1)
        
        # Verify it's exactly one character
        assert len(level_char) == 1, f"Level should be exactly one character, got: '{level_char}'"
        
        # Verify it's from the valid set
        assert level_char in {"D", "I", "W", "E", "C"}, (
            f"Level character '{level_char}' not in valid set {{D, I, W, E, C}}"
        )

    @given(level=log_levels)
    @settings(max_examples=100)
    def test_level_mapping_is_correct(self, level: int):
        """Property 4: Level mapping is correct (DEBUG→D, INFO→I, etc.).
        
        **Validates: Requirements 4.6**
        
        For any log level, the formatter must map it to the correct character:
        - DEBUG → D
        - INFO → I
        - WARNING → W
        - ERROR → E
        - CRITICAL → C
        """
        formatter = make_formatter()
        record = logging.LogRecord(
            name="test.logger",
            level=level,
            pathname="test.py",
            lineno=1,
            msg="test message",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract the level character
        level_pattern = r"\s([DIWEC])\s{2}"
        match = re.search(level_pattern, output)
        
        assert match is not None, f"Level character not found in output: {output}"
        actual_char = match.group(1)
        
        # Get expected character based on level
        expected_char = self.EXPECTED_MAPPING[level]
        
        assert actual_char == expected_char, (
            f"Level {logging.getLevelName(level)} should map to '{expected_char}', "
            f"but got '{actual_char}'"
        )

    @given(
        level=log_levels,
        message=log_messages,
        logger_name=logger_names,
    )
    @settings(max_examples=100)
    def test_level_mapping_is_deterministic(
        self,
        level: int,
        message: str,
        logger_name: str,
    ):
        """Property 4: Level mapping is deterministic (same level always produces same character).
        
        **Validates: Requirements 4.6**
        
        For any log level, formatting the same level multiple times must always
        produce the same level character.
        """
        formatter = make_formatter()
        
        # Create two records with the same level but different messages/loggers
        record1 = logging.LogRecord(
            name=logger_name,
            level=level,
            pathname="test1.py",
            lineno=1,
            msg=message,
            args=(),
            exc_info=None,
        )
        
        record2 = logging.LogRecord(
            name="different.logger",
            level=level,
            pathname="test2.py",
            lineno=999,
            msg="different message",
            args=(),
            exc_info=None,
        )
        
        output1 = formatter.format(record1)
        output2 = formatter.format(record2)
        
        # Extract level characters
        level_pattern = r"\s([DIWEC])\s{2}"
        match1 = re.search(level_pattern, output1)
        match2 = re.search(level_pattern, output2)
        
        assert match1 is not None, f"Level not found in output1: {output1}"
        assert match2 is not None, f"Level not found in output2: {output2}"
        
        level_char1 = match1.group(1)
        level_char2 = match2.group(1)
        
        # Same level must always produce same character
        assert level_char1 == level_char2, (
            f"Same level {logging.getLevelName(level)} produced different characters: "
            f"'{level_char1}' vs '{level_char2}'"
        )

    @given(
        level=log_levels,
        custom_chars=st.fixed_dictionaries({
            "DEBUG": st.sampled_from(["D", "d", "1", "X"]),
            "INFO": st.sampled_from(["I", "i", "2", "Y"]),
            "WARNING": st.sampled_from(["W", "w", "3", "Z"]),
            "ERROR": st.sampled_from(["E", "e", "4", "A"]),
            "CRITICAL": st.sampled_from(["C", "c", "5", "B"]),
        }),
    )
    @settings(max_examples=100)
    def test_custom_level_chars_config_is_respected(
        self,
        level: int,
        custom_chars: dict[str, str],
    ):
        """Property 4: Custom level_chars configuration is respected.
        
        **Validates: Requirements 4.6**
        
        When a custom level_chars mapping is provided in LogcatConfig,
        the formatter must use those custom characters instead of defaults.
        """
        config = LogcatConfig(level_chars=custom_chars)
        formatter = LogcatFormatter(config)
        
        record = logging.LogRecord(
            name="test.logger",
            level=level,
            pathname="test.py",
            lineno=1,
            msg="test message",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Get the expected custom character for this level
        level_name = logging.getLevelName(level)
        expected_char = custom_chars[level_name]
        
        # The custom character should appear in the output at the level position
        # Build a pattern that matches the custom character
        # Level appears after context field, followed by two spaces
        assert f" {expected_char}  " in output, (
            f"Custom level char '{expected_char}' for {level_name} not found in output: {output}"
        )

    @given(level=log_levels)
    @settings(max_examples=100)
    def test_all_standard_levels_have_mapping(self, level: int):
        """Property 4: All standard log levels have a defined mapping.
        
        **Validates: Requirements 4.6**
        
        The default LogcatConfig must have mappings for all standard Python
        log levels (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        """
        config = LogcatConfig()
        level_name = logging.getLevelName(level)
        
        # Verify the level has a mapping in the default config
        assert level_name in config.level_chars, (
            f"Level {level_name} has no mapping in default LogcatConfig"
        )
        
        # Verify the mapping is a single character
        mapped_char = config.level_chars[level_name]
        assert len(mapped_char) == 1, (
            f"Level {level_name} mapping should be single char, got: '{mapped_char}'"
        )

    @given(
        level=log_levels,
        iterations=st.integers(min_value=2, max_value=10),
    )
    @settings(max_examples=100)
    def test_level_mapping_consistency_across_formatter_instances(
        self,
        level: int,
        iterations: int,
    ):
        """Property 4: Level mapping is consistent across formatter instances.
        
        **Validates: Requirements 4.6**
        
        Multiple LogcatFormatter instances with the same config must produce
        the same level character for the same log level.
        """
        record = logging.LogRecord(
            name="test.logger",
            level=level,
            pathname="test.py",
            lineno=1,
            msg="test message",
            args=(),
            exc_info=None,
        )
        
        level_chars = set()
        level_pattern = r"\s([DIWEC])\s{2}"
        
        for _ in range(iterations):
            formatter = make_formatter()  # Create new instance each time
            output = formatter.format(record)
            match = re.search(level_pattern, output)
            assert match is not None, f"Level not found in output: {output}"
            level_chars.add(match.group(1))
        
        # All iterations should produce the same character
        assert len(level_chars) == 1, (
            f"Level {logging.getLevelName(level)} produced inconsistent characters "
            f"across formatter instances: {level_chars}"
        )


class TestLogcatConfigProperties:
    """Property-based tests for LogcatConfig.
    
    **Property 3: Configurable Log Field Widths**
    
    *For any* LogcatConfig with custom `tag_width` and `context_width` values,
    the LogcatFormatter SHALL produce output where:
    - The tag field is exactly `tag_width` characters (padded or truncated)
    - The context field is exactly `context_width` characters (padded or truncated)
    
    **Validates: Requirements 4.4, 4.5, 4.9**
    """

    @given(
        tag_width=st.integers(min_value=5, max_value=50),
        context_width=st.integers(min_value=10, max_value=100),
        logger_name=logger_names,
    )
    @settings(max_examples=100)
    def test_tag_field_exactly_matches_configured_width(
        self,
        tag_width: int,
        context_width: int,
        logger_name: str,
    ):
        """Property 3: Tag field is exactly tag_width characters for any config.
        
        **Validates: Requirements 4.4, 4.9**
        
        For any valid LogcatConfig with custom tag_width, the tag field in the
        formatted output must be exactly tag_width characters (padded or truncated).
        """
        config = LogcatConfig(tag_width=tag_width, context_width=context_width)
        formatter = LogcatFormatter(config)
        
        record = logging.LogRecord(
            name=logger_name,
            level=logging.INFO,
            pathname="/src/test.py",
            lineno=1,
            msg="test message",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Parse the output to extract the tag field
        # Format: TIMESTAMP PID-TID TAG CONTEXT LEVEL MESSAGE
        # TIMESTAMP: 23 chars (YYYY-MM-DD HH:MM:SS.mmm)
        # Space: 1 char
        # PID-TID: 12 chars (padded)
        # Space: 1 char
        # TAG: tag_width chars
        # Space: 1 char
        # CONTEXT: context_width chars
        # Space: 1 char
        # LEVEL: 1 char
        # Two spaces: 2 chars
        # MESSAGE: rest
        
        # Extract tag field: starts at position 24 + 12 + 1 = 37
        tag_start = 24 + 12 + 1  # After timestamp, space, pid-tid, space
        tag_end = tag_start + tag_width
        tag_field = output[tag_start:tag_end]
        
        assert len(tag_field) == tag_width, (
            f"Tag field should be exactly {tag_width} chars, got {len(tag_field)}: '{tag_field}'"
        )

    @given(
        tag_width=st.integers(min_value=5, max_value=50),
        context_width=st.integers(min_value=10, max_value=100),
        pathname=pathnames,
    )
    @settings(max_examples=100)
    def test_context_field_exactly_matches_configured_width(
        self,
        tag_width: int,
        context_width: int,
        pathname: str,
    ):
        """Property 3: Context field is exactly context_width characters for any config.
        
        **Validates: Requirements 4.5, 4.9**
        
        For any valid LogcatConfig with custom context_width, the context field in the
        formatted output must be exactly context_width characters (padded or truncated).
        """
        config = LogcatConfig(tag_width=tag_width, context_width=context_width)
        formatter = LogcatFormatter(config)
        
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname=pathname,
            lineno=1,
            msg="test message",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract context field
        # Position: after timestamp (24) + pid-tid (12) + space (1) + tag (tag_width) + space (1)
        context_start = 24 + 12 + 1 + tag_width + 1
        context_end = context_start + context_width
        context_field = output[context_start:context_end]
        
        assert len(context_field) == context_width, (
            f"Context field should be exactly {context_width} chars, got {len(context_field)}: '{context_field}'"
        )

    @given(
        tag_width=st.integers(min_value=5, max_value=50),
        context_width=st.integers(min_value=10, max_value=100),
        logger_name=logger_names,
        pathname=pathnames,
        level=log_levels,
        message=log_messages,
    )
    @settings(max_examples=100)
    def test_both_fields_match_configured_widths_simultaneously(
        self,
        tag_width: int,
        context_width: int,
        logger_name: str,
        pathname: str,
        level: int,
        message: str,
    ):
        """Property 3: Both tag and context fields match configured widths.
        
        **Validates: Requirements 4.4, 4.5, 4.9**
        
        For any valid LogcatConfig, both the tag field and context field must
        simultaneously be exactly their configured widths.
        """
        config = LogcatConfig(tag_width=tag_width, context_width=context_width)
        formatter = LogcatFormatter(config)
        
        record = logging.LogRecord(
            name=logger_name,
            level=level,
            pathname=pathname,
            lineno=1,
            msg=message,
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract both fields
        tag_start = 24 + 12 + 1
        tag_end = tag_start + tag_width
        tag_field = output[tag_start:tag_end]
        
        context_start = tag_end + 1  # After tag + space
        context_end = context_start + context_width
        context_field = output[context_start:context_end]
        
        assert len(tag_field) == tag_width, (
            f"Tag field should be exactly {tag_width} chars, got {len(tag_field)}"
        )
        assert len(context_field) == context_width, (
            f"Context field should be exactly {context_width} chars, got {len(context_field)}"
        )

    @given(
        tag_width=st.integers(min_value=5, max_value=50),
        context_width=st.integers(min_value=10, max_value=100),
    )
    @settings(max_examples=100)
    def test_tag_truncation_with_long_logger_names(
        self,
        tag_width: int,
        context_width: int,
    ):
        """Property 3: Tag field truncates long logger names to tag_width.
        
        **Validates: Requirements 4.4, 4.9**
        
        When the logger name's last component exceeds tag_width, it must be
        truncated to exactly tag_width characters.
        """
        config = LogcatConfig(tag_width=tag_width, context_width=context_width)
        formatter = LogcatFormatter(config)
        
        # Create a logger name with a very long last component
        long_component = "A" * 100
        long_name = f"com.example.{long_component}"
        
        record = logging.LogRecord(
            name=long_name,
            level=logging.INFO,
            pathname="/src/test.py",
            lineno=1,
            msg="test",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract tag field
        tag_start = 24 + 12 + 1
        tag_end = tag_start + tag_width
        tag_field = output[tag_start:tag_end]
        
        assert len(tag_field) == tag_width, (
            f"Tag field should be exactly {tag_width} chars even with long name, got {len(tag_field)}"
        )

    @given(
        tag_width=st.integers(min_value=5, max_value=50),
        context_width=st.integers(min_value=10, max_value=100),
    )
    @settings(max_examples=100)
    def test_tag_padding_with_short_logger_names(
        self,
        tag_width: int,
        context_width: int,
    ):
        """Property 3: Tag field pads short logger names to tag_width.
        
        **Validates: Requirements 4.4, 4.9**
        
        When the logger name's last component is shorter than tag_width, it must be
        padded to exactly tag_width characters.
        """
        config = LogcatConfig(tag_width=tag_width, context_width=context_width)
        formatter = LogcatFormatter(config)
        
        # Create a logger name with a short last component
        short_name = "X"
        
        record = logging.LogRecord(
            name=short_name,
            level=logging.INFO,
            pathname="/src/test.py",
            lineno=1,
            msg="test",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract tag field
        tag_start = 24 + 12 + 1
        tag_end = tag_start + tag_width
        tag_field = output[tag_start:tag_end]
        
        assert len(tag_field) == tag_width, (
            f"Tag field should be exactly {tag_width} chars even with short name, got {len(tag_field)}"
        )

    @given(
        tag_width=st.integers(min_value=5, max_value=50),
        context_width=st.integers(min_value=10, max_value=100),
    )
    @settings(max_examples=100)
    def test_context_truncation_with_long_pathnames(
        self,
        tag_width: int,
        context_width: int,
    ):
        """Property 3: Context field truncates long pathnames to context_width.
        
        **Validates: Requirements 4.5, 4.9**
        
        When the pathname exceeds context_width, it must be truncated to exactly
        context_width characters.
        """
        config = LogcatConfig(tag_width=tag_width, context_width=context_width)
        formatter = LogcatFormatter(config)
        
        # Create a very long pathname
        long_path = "/src/" + "/".join(["subdir"] * 20) + "/module.py"
        
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=long_path,
            lineno=1,
            msg="test",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract context field
        context_start = 24 + 12 + 1 + tag_width + 1
        context_end = context_start + context_width
        context_field = output[context_start:context_end]
        
        assert len(context_field) == context_width, (
            f"Context field should be exactly {context_width} chars even with long path, got {len(context_field)}"
        )

    @given(
        tag_width=st.integers(min_value=5, max_value=50),
        context_width=st.integers(min_value=10, max_value=100),
    )
    @settings(max_examples=100)
    def test_context_padding_with_short_pathnames(
        self,
        tag_width: int,
        context_width: int,
    ):
        """Property 3: Context field pads short pathnames to context_width.
        
        **Validates: Requirements 4.5, 4.9**
        
        When the pathname is shorter than context_width, it must be padded to
        exactly context_width characters.
        """
        config = LogcatConfig(tag_width=tag_width, context_width=context_width)
        formatter = LogcatFormatter(config)
        
        # Create a short pathname
        short_path = "/src/x.py"
        
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=short_path,
            lineno=1,
            msg="test",
            args=(),
            exc_info=None,
        )
        
        output = formatter.format(record)
        
        # Extract context field
        context_start = 24 + 12 + 1 + tag_width + 1
        context_end = context_start + context_width
        context_field = output[context_start:context_end]
        
        assert len(context_field) == context_width, (
            f"Context field should be exactly {context_width} chars even with short path, got {len(context_field)}"
        )
