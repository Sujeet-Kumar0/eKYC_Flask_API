# OpenAPI Generator Integration

This document describes how to use OpenAPI Generator to generate client SDKs and server stubs from the KYC API specification.

**Requirements: 2.6** - Documentation for running OpenAPI Generator with custom templates.

## Overview

The KYC API uses [OpenAPI Generator](https://github.com/OpenAPITools/openapi-generator) to generate:
- Python client SDK for API consumers
- Type-safe request/response models
- API documentation

The OpenAPI specification is the **single source of truth** for API contracts, located at `openapi/kyc-api.yaml`.

## Quick Start

### Running the Generator Script

The primary way to generate models is using the provided shell script:

```bash
# Generate Python client (default) to openapi_models/
./scripts/generate_openapi.sh

# Generate using Docker (no local installation required)
./scripts/generate_openapi.sh --docker

# Generate with custom generator type
./scripts/generate_openapi.sh -g python-pydantic-v1

# Generate to a custom output directory
./scripts/generate_openapi.sh -o custom-output

# Combine options
./scripts/generate_openapi.sh -g python-pydantic-v1 -o gen-pydantic --docker
```

## Installation Options

Before running the script (without Docker), you need OpenAPI Generator installed:

### Option 1: npm (Recommended)
```bash
npm install @openapitools/openapi-generator-cli -g
```

### Option 2: Homebrew (macOS)
```bash
brew install openapi-generator
```

### Option 3: Docker (No installation)
```bash
# No installation needed - just use the --docker flag
./scripts/generate_openapi.sh --docker
```

### Option 4: Manual JAR
Download from [releases](https://github.com/OpenAPITools/openapi-generator/releases) and place in a known location. The script will auto-detect JARs in common locations.

## Script Options

| Option | Description | Default |
|--------|-------------|---------|
| `-g, --generator` | Generator type (see available generators below) | `python` |
| `-o, --output` | Output directory for generated code | `openapi_models` |
| `--docker` | Use Docker instead of local CLI | `false` |
| `-h, --help` | Show help message | - |

## Available Generators

| Generator | Description | Use Case |
|-----------|-------------|----------|
| `python` | Standard Python client with urllib3 | Default client SDK |
| `python-pydantic-v1` | Python client with Pydantic v1 models | When Pydantic validation is needed |
| `python-fastapi` | FastAPI server stub | Generating FastAPI server code |

## Generated Package Structure

The generated code is placed in the `openapi_models/` directory by default:

```
openapi_models/
├── openapi_models/           # Main Python package
│   ├── __init__.py           # Package exports (models, APIs, exceptions)
│   ├── api/                  # API client classes
│   │   ├── aadhaar_api.py    # Aadhaar endpoints client
│   │   ├── face_match_api.py # Face match endpoints client
│   │   ├── health_api.py     # Health check endpoints client
│   │   └── pan_api.py        # PAN endpoints client
│   ├── models/               # Request/response models
│   │   ├── image_request.py
│   │   ├── face_match_request.py
│   │   ├── aadhaar_front_response.py
│   │   ├── aadhaar_back_response.py
│   │   ├── pan_response.py
│   │   ├── face_match_response.py
│   │   ├── aadhaar_masking_response.py
│   │   ├── error_response.py
│   │   └── ...
│   ├── api_client.py         # HTTP client implementation
│   ├── configuration.py      # Client configuration
│   └── exceptions.py         # Custom exceptions
├── docs/                     # Generated API documentation
├── test/                     # Generated test stubs
├── README.md                 # Client usage guide
├── pyproject.toml            # Package configuration
└── requirements.txt          # Dependencies
```

## Importing and Using Generated Models

### Basic Model Imports

```python
# Import models directly from the package
from openapi_models import (
    ImageRequest,
    FaceMatchRequest,
    AadhaarFrontResponse,
    AadhaarBackResponse,
    PANResponse,
    FaceMatchResponse,
    AadhaarMaskingResponse,
    ErrorResponse,
)

# Or import from the models subpackage
from openapi_models.models import ImageRequest, FaceMatchRequest
```

### Available Models

| Model | Description |
|-------|-------------|
| `ImageRequest` | Request containing image data (base64 or URL) |
| `FaceMatchRequest` | Request with two images for face matching |
| `AadhaarFrontResponse` | Response with Aadhaar front card data |
| `AadhaarBackResponse` | Response with Aadhaar back card data |
| `PANResponse` | Response with PAN card data |
| `FaceMatchResponse` | Response with face match result |
| `AadhaarMaskingResponse` | Response with masked Aadhaar image |
| `ErrorResponse` | Standard error response |
| `LivenessResponse` | Health check liveness response |
| `ReadinessResponse` | Health check readiness response |

### Using Models in Use Cases

```python
# Example: Using generated models in a use case
from openapi_models import ImageRequest, AadhaarFrontResponse

class ExtractAadhaarFrontUseCase:
    def execute(self, request: ImageRequest) -> AadhaarFrontResponse:
        # Process the request
        image_data = request.image
        
        # ... extraction logic ...
        
        return AadhaarFrontResponse(
            success=True,
            data=extracted_data
        )
```

### Using Models in Flask Blueprints

```python
from flask import Blueprint, request, jsonify
from openapi_models import ImageRequest, AadhaarFrontResponse

aadhaar_bp = Blueprint('aadhaar', __name__)

@aadhaar_bp.route('/extract/front', methods=['POST'])
def extract_front():
    # Convert HTTP request to generated model
    image_request = ImageRequest(image=request.json.get('image'))
    
    # Call use case
    response = use_case.execute(image_request)
    
    # Return response
    return jsonify(response.to_dict())
```

## Using Custom Templates

OpenAPI Generator supports custom templates for fine-grained control over generated code.

### Creating Custom Templates

1. **Export default templates** to use as a starting point:
   ```bash
   openapi-generator-cli author template -g python -o templates/python
   ```

2. **Modify templates** in the `templates/python/` directory as needed.

3. **Generate with custom templates**:
   ```bash
   openapi-generator-cli generate \
       -g python \
       -i openapi/kyc-api.yaml \
       -o openapi_models \
       -t templates/python \
       --additional-properties="packageName=openapi_models"
   ```

### Template Customization Examples

Common customizations include:
- Adding custom validation logic
- Modifying serialization behavior
- Adding custom imports or base classes
- Changing naming conventions

### Using Custom Templates with the Script

To use custom templates with the provided script, modify `scripts/generate_openapi.sh`:

```bash
# Add template directory option
TEMPLATE_DIR="templates/python"

openapi-generator-cli generate \
    -g "$GENERATOR" \
    -i "$PROJECT_ROOT/$INPUT_SPEC" \
    -o "$PROJECT_ROOT/$OUTPUT_DIR" \
    -t "$PROJECT_ROOT/$TEMPLATE_DIR" \
    --additional-properties="$ADDITIONAL_PROPERTIES"
```

## Configuration Options

### Additional Properties

The script uses these default additional properties:

```bash
ADDITIONAL_PROPERTIES="packageName=openapi_models,projectName=kyc-api-client,packageVersion=1.0.0"
```

Common additional properties for Python generator:

| Property | Description | Default |
|----------|-------------|---------|
| `packageName` | Python package name | `openapi_models` |
| `projectName` | Project name for setup.py | `kyc-api-client` |
| `packageVersion` | Package version | `1.0.0` |
| `generateSourceCodeOnly` | Only generate source code | `false` |
| `library` | HTTP library (urllib3, asyncio) | `urllib3` |

### Modifying Configuration

Edit `scripts/generate_openapi.sh` to customize:

```bash
# Example: Generate with asyncio support
ADDITIONAL_PROPERTIES="packageName=openapi_models,library=asyncio"
```

## IntelliJ IDEA Integration

IntelliJ IDEA has built-in OpenAPI Generator support:

1. Right-click on `openapi/kyc-api.yaml`
2. Select "OpenAPI Generator" → "Generate Code"
3. Configure generator options in the dialog

## Workflow

### When to Regenerate

Regenerate models when:
1. **OpenAPI spec changes**: Any modification to `openapi/kyc-api.yaml`
2. **Adding new endpoints**: New API routes added to the spec
3. **Changing request/response schemas**: Model structure changes

### Regeneration Steps

```bash
# 1. Update OpenAPI Spec
# Edit openapi/kyc-api.yaml

# 2. Regenerate Code
./scripts/generate_openapi.sh

# 3. Review Changes
git diff openapi_models/

# 4. Run Tests
poetry run pytest

# 5. Commit
git add openapi/kyc-api.yaml openapi_models/
git commit -m "Update API models"
```

## Troubleshooting

### "openapi-generator-cli not found"
Install using one of the methods above, or use `--docker` flag.

### "Java not found"
Install Java 11+ or use `--docker` flag.

### Generation fails with validation errors
Check the OpenAPI spec for syntax errors:
```bash
openapi-generator-cli validate -i openapi/kyc-api.yaml
```

### Import errors after regeneration
Ensure the `openapi_models` package is in your Python path:
```bash
# Add to pyproject.toml or setup.py
# Or use: export PYTHONPATH="${PYTHONPATH}:./openapi_models"
```

### Docker permission issues
On Linux, you may need to run Docker with appropriate permissions:
```bash
sudo ./scripts/generate_openapi.sh --docker
# Or add your user to the docker group
```

## Related Documentation

- [OpenAPI Generator Documentation](https://openapi-generator.tech/docs/generators/python)
- [OpenAPI Specification](https://swagger.io/specification/)
- [Project Architecture](./ARCHITECTURE.md)
- [API Documentation](./API.md)
