# Design Document: API Framework Abstraction

## Overview

This design document describes the technical implementation for API framework abstraction, OpenAPI Generator integration, IDE run configurations, and enhanced Android-style logging. The design builds upon the existing Clean Architecture foundation established in the project-modernization spec.

The key goals are:
1. Enable swapping web frameworks (Flask/FastAPI/Django) without modifying business logic
2. Use OpenAPI Generator as the single source of truth for API contracts
3. Provide complete IDE run configurations for development workflows
4. Implement Android logcat-style logging for improved log readability
5. Migrate from custom DTOs to OpenAPI-generated models

## Architecture

### High-Level Component Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        App Layer (Swappable)                        │
├─────────────────┬─────────────────┬─────────────────────────────────┤
│   Flask App     │   FastAPI App   │   Django App (Future)           │
│   (Current)     │   (Optional)    │                                 │
│   app/flask/    │   app/fastapi/  │   app/django/                   │
└────────┬────────┴────────┬────────┴─────────────────────────────────┘
         │                 │
         ▼                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    Application Interface (Ports)                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  ApplicationPort Protocol                                    │   │
│  │  - extract_aadhaar_front(request) -> AadhaarFrontResponse   │   │
│  │  - extract_aadhaar_back(request) -> AadhaarBackResponse     │   │
│  │  - extract_pan(request) -> PANResponse                      │   │
│  │  - match_faces(request) -> FaceMatchResponse                │   │
│  │  - mask_aadhaar(request) -> AadhaarMaskingResponse          │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Use Cases (Framework Agnostic)                  │
│  Uses: Generated Models from openapi_models package                 │
│  - ExtractAadhaarFrontUseCase                                       │
│  - ExtractAadhaarBackUseCase                                        │
│  - ExtractPANUseCase                                                │
│  - MatchFacesUseCase                                                │
│  - MaskAadhaarUseCase                                               │
└─────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Domain Layer (Pure Business Logic)              │
│  - Entities: Aadhaar, PAN, FaceMatch                                │
│  - Value Objects: AadhaarNumber, PANNumber, Address, Confidence     │
│  - Validators: AadhaarValidator, PANValidator                       │
└─────────────────────────────────────────────────────────────────────┘
```

### Framework Abstraction Pattern

The framework abstraction follows the Ports and Adapters (Hexagonal) architecture pattern:

```
┌──────────────────────────────────────────────────────────────────┐
│                         External World                            │
│  HTTP Requests ──► Flask/FastAPI/Django Adapters                 │
└──────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                    ApplicationPort (Interface)                    │
│  Defines contract between frameworks and use cases               │
└──────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                         Use Cases                                 │
│  Business logic orchestration - NO framework imports             │
│  Uses generated models from openapi_models package               │
└──────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                      Domain + Infrastructure                      │
│  Domain: Pure business rules                                      │
│  Infrastructure: External service adapters (OCR, ML, etc.)       │
└──────────────────────────────────────────────────────────────────┘
```

### Log Format Design (Android Logcat Style)

```
TIMESTAMP             PID-TID      TAG                  CONTEXT                              LVL MESSAGE
2026-01-29 23:41:06.172 17803-18909 AadhaarExtractor     kyc_api.use_cases.extract            I   req:[abc123] Processing front image
2026-01-29 23:41:06.250 17803-18909 OCRAdapter           kyc_api.infra.ocr                    D   req:[abc123] GCP Vision call completed
2026-01-29 23:41:06.300 17803-18909 FaceMatch            kyc_api.use_cases.match              E   req:[abc123] Face detection failed
```

## Components and Interfaces

### 1. ApplicationPort Protocol

```python
from typing import Protocol, runtime_checkable
from openapi_models import (
    ImageRequest,
    FaceMatchRequest,
    AadhaarFrontResponse,
    AadhaarBackResponse,
    PANResponse,
    FaceMatchResponse,
    AadhaarMaskingResponse,
)

@runtime_checkable
class ApplicationPort(Protocol):
    """Port interface that web frameworks implement.
    
    Requirements: 1.1 - Framework-agnostic application interface.
    All request/response types use generated models (Req 5.1).
    """

    def extract_aadhaar_front(self, request: ImageRequest) -> AadhaarFrontResponse:
        """Extract data from Aadhaar front image."""
        ...

    def extract_aadhaar_back(self, request: ImageRequest) -> AadhaarBackResponse:
        """Extract data from Aadhaar back image."""
        ...

    def extract_pan(self, request: ImageRequest) -> PANResponse:
        """Extract data from PAN card image."""
        ...

    def match_faces(self, request: FaceMatchRequest) -> FaceMatchResponse:
        """Match faces between two images."""
        ...

    def mask_aadhaar(self, request: ImageRequest) -> AadhaarMaskingResponse:
        """Mask Aadhaar number in image."""
        ...


class HealthPort(Protocol):
    """Port interface for health check endpoints."""

    def liveness(self) -> LivenessResponse:
        """Check if the application process is running."""
        ...

    def readiness(self) -> ReadinessResponse:
        """Check if the application is ready to serve traffic."""
        ...
```

### 2. LogcatFormatter

```python
from dataclasses import dataclass, field
import logging

@dataclass
class LogcatConfig:
    """Configuration for logcat-style formatting.
    
    Requirements: 4.4, 4.5, 4.9 - Configurable field widths.
    """
    tag_width: int = 20
    context_width: int = 35
    include_pid: bool = True
    include_tid: bool = True
    level_chars: dict[str, str] = field(default_factory=lambda: {
        "DEBUG": "D",
        "INFO": "I",
        "WARNING": "W",
        "ERROR": "E",
        "CRITICAL": "C",
    })


class LogcatFormatter(logging.Formatter):
    """Android logcat-style formatter.
    
    Requirements: 4.1-4.8 - Logcat format implementation.
    
    Format: TIMESTAMP PID-TID TAG CONTEXT LEVEL MESSAGE
    """
    
    def __init__(self, config: LogcatConfig | None = None):
        super().__init__()
        self.config = config or LogcatConfig()
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record in logcat style."""
        # Implementation in infrastructure/logging/logcat_formatter.py
        ...
```

### 3. OpenAPI Generator Configuration

The project uses OpenAPI Generator CLI (not Python-based generators) via shell script:

```bash
# scripts/generate_openapi.sh
#!/bin/bash
# Requirements: 2.1, 2.2 - OpenAPI Generator integration

GENERATOR="${1:-python}"
OUTPUT_DIR="${2:-gen}"
SPEC_FILE="openapi/kyc-api.yaml"

openapi-generator-cli generate \
    -i "$SPEC_FILE" \
    -g "$GENERATOR" \
    -o "$OUTPUT_DIR" \
    --additional-properties=packageName=openapi_client
```

## Data Models

### Generated Models (from OpenAPI) - Single Source of Truth

All request/response models are generated by OpenAPI Generator and serve as the single source of truth (Requirement 5.1, 5.5):

| Model | Description | Source |
|-------|-------------|--------|
| `ImageRequest` | Request with image data (base64 or URL) | `openapi_models.ImageRequest` |
| `FaceMatchRequest` | Request with two images for matching | `openapi_models.FaceMatchRequest` |
| `AadhaarFrontResponse` | Response with Aadhaar front data | `openapi_models.AadhaarFrontResponse` |
| `AadhaarBackResponse` | Response with Aadhaar back data | `openapi_models.AadhaarBackResponse` |
| `PANResponse` | Response with PAN data | `openapi_models.PANResponse` |
| `FaceMatchResponse` | Response with face match result | `openapi_models.FaceMatchResponse` |
| `AadhaarMaskingResponse` | Response with masked image | `openapi_models.AadhaarMaskingResponse` |
| `ErrorResponse` | Standard error response | `openapi_models.ErrorResponse` |

### Image Source Detection Utility

```python
# src/kyc_api/application/utils/image_loader.py

from enum import Enum

class ImageSourceType(Enum):
    BASE64 = "base64"
    URL = "url"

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
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Framework Isolation

*For any* Python file in the `application/use_cases/` or `domain/` directories, that file SHALL NOT contain any imports from web framework packages (flask, fastapi, django, starlette, werkzeug).

**Validates: Requirements 1.2, 1.4, 1.5**

This property ensures that business logic remains completely decoupled from web framework concerns. We can verify this by scanning all Python files in the use_cases and domain directories and checking that no framework-specific imports exist.

### Property 2: Log Format Consistency

*For any* log record formatted by LogcatFormatter, the output string SHALL match the pattern:
`^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} \d+-\d+ .{tag_width} .{context_width} [DIWEC]  .+$`

Where:
- Timestamp has millisecond precision (exactly 3 decimal places)
- PID and TID are positive integers separated by hyphen
- Tag field is exactly `tag_width` characters
- Context field is exactly `context_width` characters
- Level is exactly one character from {D, I, W, E, C}

**Validates: Requirements 4.1, 4.2, 4.3, 4.6, 4.7**

### Property 3: Configurable Log Field Widths

*For any* LogcatConfig with custom `tag_width` and `context_width` values, the LogcatFormatter SHALL produce output where:
- The tag field is exactly `tag_width` characters (padded or truncated)
- The context field is exactly `context_width` characters (padded or truncated)

**Validates: Requirements 4.4, 4.5, 4.9**

### Property 4: Level Character Mapping

*For any* log level in {DEBUG, INFO, WARNING, ERROR, CRITICAL}, the LogcatFormatter SHALL map it to exactly one character in {D, I, W, E, C} respectively.

**Validates: Requirements 4.6**

### Property 5: Generated Models Usage

*For any* Python file in the `application/use_cases/` directory that imports request/response types, those imports SHALL come from `openapi_models` package, NOT from custom DTO files in `application/dto/`.

**Validates: Requirements 5.1, 5.3, 5.6**

## Error Handling

### Framework Layer Errors

| Error Type | HTTP Status | Handling |
|------------|-------------|----------|
| Validation Error | 400 | Return ErrorResponse with validation details |
| Authentication Error | 401 | Return ErrorResponse with auth failure message |
| Not Found | 404 | Return ErrorResponse with resource not found |
| Internal Error | 500 | Log error, return generic ErrorResponse |

### Use Case Layer Errors

Use cases raise domain-specific exceptions that framework adapters translate to HTTP responses:

```python
class DocumentExtractionError(Exception):
    """Raised when document extraction fails."""
    pass

class FaceMatchError(Exception):
    """Raised when face matching fails."""
    pass

class ValidationError(Exception):
    """Raised when input validation fails."""
    pass
```

### Logging Errors

The LogcatFormatter handles edge cases gracefully:
- Missing correlation ID: Omit prefix, log message only
- Very long logger names: Truncate with ellipsis
- Missing module path: Use empty context field
- Exception in formatting: Fall back to basic format

## Testing Strategy

### Dual Testing Approach

This design requires both unit tests and property-based tests for comprehensive coverage:

1. **Unit Tests**: Verify specific examples, edge cases, and error conditions
2. **Property Tests**: Verify universal properties across all valid inputs

### Property-Based Testing Configuration

- **Library**: Hypothesis (Python)
- **Minimum iterations**: 100 per property test
- **Tag format**: `Feature: api-framework-abstraction, Property {N}: {property_text}`

### Test Categories

| Category | Test Type | Coverage |
|----------|-----------|----------|
| Framework Isolation | Property | Req 1.2, 1.4, 1.5 |
| Log Format | Property | Req 4.1-4.7 |
| Log Configuration | Property | Req 4.4, 4.5, 4.9 |
| Level Mapping | Property | Req 4.6 |
| Generated Models | Property | Req 5.1, 5.3 |
| Run Configurations | Unit | Req 3.1-3.6 |
| OpenAPI Script | Unit | Req 2.2, 2.3 |
| Image Source Detection | Unit | Req 5.4 |

### Unit Test Examples

```python
# tests/unit/infrastructure/test_logcat_formatter.py

def test_logcat_format_basic():
    """Test basic logcat format output."""
    formatter = LogcatFormatter()
    record = logging.LogRecord(
        name="TestLogger",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg="Test message",
        args=(),
        exc_info=None
    )
    output = formatter.format(record)
    assert " I  " in output  # INFO level
    assert "Test message" in output

def test_logcat_timestamp_precision():
    """Test timestamp has millisecond precision."""
    formatter = LogcatFormatter()
    record = make_log_record("test")
    output = formatter.format(record)
    # Verify timestamp format: YYYY-MM-DD HH:MM:SS.mmm
    timestamp_pattern = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}"
    assert re.match(timestamp_pattern, output)
```

### Property Test Examples

```python
# tests/property/test_logcat_formatter_pbt.py

from hypothesis import given, strategies as st

@given(
    tag_width=st.integers(min_value=5, max_value=50),
    context_width=st.integers(min_value=5, max_value=50),
    logger_name=st.text(min_size=1, max_size=100),
    message=st.text(min_size=1, max_size=500)
)
def test_field_widths_are_consistent(tag_width, context_width, logger_name, message):
    """
    Feature: api-framework-abstraction, Property 3: Configurable Log Field Widths
    
    For any LogcatConfig with custom tag_width and context_width values,
    the LogcatFormatter SHALL produce output where fields match configured widths.
    """
    config = LogcatConfig(tag_width=tag_width, context_width=context_width)
    formatter = LogcatFormatter(config)
    record = make_log_record(logger_name, message)
    output = formatter.format(record)
    
    # Parse output and verify field widths
    parts = parse_logcat_output(output)
    assert len(parts.tag) == tag_width
    assert len(parts.context) == context_width
```

## File Changes

### Current State Summary

Based on project analysis:
- ✅ Flask run configuration is done (user confirmed)
- ✅ `scripts/generate_openapi.sh` exists
- ✅ `logcat_formatter.py` exists
- ✅ `image_loader.py` utility exists
- ⚠️ Custom DTOs still exist in `application/dto/` (need removal)
- ⚠️ `scripts/generate_models.py` still exists (need removal)
- ⚠️ `pyproject.toml` still has `generate-models` script entry (need removal)
- ⚠️ Use cases still import from custom DTOs (need migration to `openapi_models`)
- ❓ `openapi_models/` package - verify it exists or run OpenAPI Generator
- ❌ Pytest run configuration missing

### Files to Create

| File Path | Description |
|-----------|-------------|
| `.run/Pytest.run.xml` | IntelliJ pytest run configuration (Req 3.5) |
| `openapi_models/` | Generated models from OpenAPI spec (run `scripts/generate_openapi.sh`) |

### Files to Modify

| File Path | Modification |
|-----------|--------------|
| `pyproject.toml` | Remove `generate-models` script entry from `[tool.poetry.scripts]` (Req 2.8) |
| `src/kyc_api/application/use_cases/extract_aadhaar_front.py` | Update imports to use generated models from `openapi_models` |
| `src/kyc_api/application/use_cases/extract_aadhaar_back.py` | Update imports to use generated models |
| `src/kyc_api/application/use_cases/extract_pan.py` | Update imports to use generated models |
| `src/kyc_api/application/use_cases/match_faces.py` | Update imports to use generated models |
| `src/kyc_api/application/use_cases/mask_aadhaar.py` | Update imports to use generated models |
| `src/kyc_api/app/flask/blueprints/*.py` | Update to use generated models (Req 5.6) |
| `src/kyc_api/application/ports/app_port.py` | Update type hints to use generated models |

### Files to Delete (Requirements 2.7, 2.8, 5.2)

| File Path | Reason |
|-----------|--------|
| `scripts/generate_models.py` | Remove datamodel-codegen script (Req 2.7) - use OpenAPI Generator instead |
| `src/kyc_api/application/dto/requests.py` | Remove custom DTOs (Req 5.2) - use generated models |
| `src/kyc_api/application/dto/responses.py` | Remove custom DTOs (Req 5.2) - use generated models |
| `src/kyc_api/application/dto/__init__.py` | Remove DTO package |

## Migration Strategy

### Step 1: Verify/Generate Models
```bash
# Run OpenAPI Generator to create models if not already done
./scripts/generate_openapi.sh
```

Ensure the `openapi_models` package is available for import.

### Step 2: Update Imports
Replace all imports from `kyc_api.application.dto` with imports from `openapi_models`:

```python
# Before
from kyc_api.application.dto.requests import AadhaarFrontRequest
from kyc_api.application.dto.responses import AadhaarFrontResponse

# After
from openapi_models import ImageRequest, AadhaarFrontResponse
```

### Step 3: Remove Deprecated Files
```bash
rm scripts/generate_models.py
rm -rf src/kyc_api/application/dto/
```

### Step 4: Update pyproject.toml
Remove the `generate-models` script entry from `[tool.poetry.scripts]`.

## Dependencies

### External Dependencies

| Dependency | Version | Purpose |
|------------|---------|---------|
| openapi-generator-cli | 7.7.0+ | Code generation from OpenAPI spec (external tool, not Python package) |
| hypothesis | 6.x | Property-based testing library |

### Internal Dependencies

- Existing Clean Architecture layers from project-modernization
- Structured logging infrastructure (`structured_logger.py`)
- OpenAPI specification file (`openapi/kyc-api.yaml`)
- Generated models (`openapi_models` package)

## Acceptance Criteria Traceability

| Requirement | Acceptance Criteria | Implementation |
|-------------|---------------------|----------------|
| 1.1 | Framework-agnostic interface | `app_port.py` defines ApplicationPort protocol |
| 1.2 | Flask isolation | All Flask code in `app/flask/` directory |
| 1.3 | New framework = app adapters only | Architecture enforces this pattern |
| 1.4 | Use cases framework-free | No web framework imports in use_cases |
| 1.5 | Domain framework-agnostic | No web framework imports in domain |
| 1.6 | FastAPI support | Architecture supports adding `app/fastapi/` |
| 2.1 | OpenAPI Generator only | `scripts/generate_openapi.sh` |
| 2.2 | Shell script for generation | `scripts/generate_openapi.sh` |
| 2.3 | Output to gen/ | Script outputs to `gen/` directory |
| 2.4 | OpenAPI as source of truth | `openapi/kyc-api.yaml` defines contracts |
| 2.5 | Regenerate on spec change | Documentation in script and README |
| 2.6 | Custom template docs | Documentation in `OPENAPI-GENERATOR.md` |
| 2.7 | No datamodel-codegen | Delete `scripts/generate_models.py` |
| 2.8 | No Poetry model scripts | Remove from pyproject.toml |
| 3.1 | Flask run config | ✅ Done (user confirmed) |
| 3.2 | Poetry interpreter | SDK_NAME in run configs |
| 3.3 | Environment variables | envs section in run configs |
| 3.4 | Working directory | WORKING_DIRECTORY in run configs |
| 3.5 | Pytest run config | `.run/Pytest.run.xml` (to create) |
| 3.6 | Gunicorn run config | `.run/Gunicorn.run.xml` ✅ Exists |
| 4.1 | Logcat format | `LogcatFormatter.format()` |
| 4.2 | Millisecond timestamp | `%Y-%m-%d %H:%M:%S.%f[:-3]` |
| 4.3 | PID-TID | `f"{pid}-{tid}"` in format |
| 4.4 | Fixed-width tag | `_format_tag()` with padding |
| 4.5 | Context identifier | `_format_context()` with module path |
| 4.6 | Single char level | `level_chars` mapping |
| 4.7 | Message with prefix | `_format_message()` with correlation |
| 4.8 | Format type selection | `format_type` config in structured_logger |
| 4.9 | Configurable widths | `LogcatConfig` dataclass |
| 5.1 | Use generated models | Import from `openapi_models` |
| 5.2 | Remove custom DTOs | Delete `application/dto/` files |
| 5.3 | Application imports | Use generated models from `openapi_models` |
| 5.4 | Image source utility | `image_loader.py` with `detect_image_source()` |
| 5.5 | Immutable contracts | Generated models not modified |
| 5.6 | Blueprint conversions | Flask blueprints use generated models |
