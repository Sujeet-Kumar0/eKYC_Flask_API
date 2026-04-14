# KYC-API

AI/ML-powered REST API for Know Your Customer (KYC) verification, providing OCR extraction and face matching services for Indian identity documents.

## Features

- **Aadhaar Card OCR**
  - Front side extraction: Name, Gender, Date of Birth, Aadhaar Number, VID, Issue Date, Photo
  - Back side extraction: Address, Aadhaar Number
  - Aadhaar number masking for privacy compliance

- **PAN Card OCR**
  - Extract: PAN Number, Name, Father's Name, Date of Birth

- **Face Matching**
  - Compare faces between two images
  - Support for both DeepFace and AWS Rekognition backends
  - Configurable matching parameters

## Tech Stack

- **Runtime**: Python 3.11+
- **Framework**: Flask 3.x with async support
- **Build System**: Poetry for dependency management
- **ML Models**: 
  - YOLO (Ultralytics) for document field detection
  - DeepFace for face matching
  - MediaPipe for face detection
- **OCR**: Google Cloud Vision API
- **Cloud Services**: 
  - Google Cloud Vision for text extraction
  - AWS Rekognition for face matching (optional)
- **Server**: Gunicorn (production)
- **Deployment**: Docker, AWS Lambda (CDK)

## Quick Start

### Prerequisites

- Python 3.11 or higher
- Poetry 1.8+
- Docker (optional)
- Google Cloud credentials (for Vision API)
- AWS credentials (optional, for Rekognition)

### Local Development

```bash
# Clone the repository
git clone <repository-url>
cd kyc-api

# Install dependencies with Poetry
poetry install

# Run development server
poetry run flask run --reload

# Run tests
poetry run pytest

# Run linting
poetry run ruff check src/ tests/
poetry run black --check src/ tests/
```

### Docker Deployment

```bash
# Build and run with docker-compose
cd docker
docker-compose up --build

# Or build manually
docker build -t kyc-api -f docker/Dockerfile .
docker run -p 5000:5000 kyc-api
```

### AWS Lambda Deployment

```bash
# Deploy with CDK
cd infra
cdk deploy --context environment=production
```

## Project Structure

```
kyc-api/
├── src/kyc_api/              # Application code (Clean Architecture)
│   ├── domain/               # Business logic, entities, validators
│   ├── application/          # Use cases, ports, DTOs
│   ├── infrastructure/       # External integrations, adapters
│   └── app/                  # HTTP handlers (Flask, Lambda)
├── tests/                    # Test suites
│   ├── unit/                 # Unit tests
│   ├── integration/          # Integration tests
│   └── property/             # Property-based tests
├── training/                 # ML training code
│   ├── datasets/             # Training datasets
│   ├── models/               # Trained model weights
│   └── scripts/              # Training scripts
├── infra/                    # CDK infrastructure
├── docker/                   # Docker configurations
├── openapi/                  # OpenAPI specification
└── .github/workflows/        # CI/CD pipelines
```

## Architecture

The project follows Clean/Hexagonal Architecture with strict layer separation:

```
┌─────────────────────────────────────────────────────────────┐
│                        APP LAYER                             │
│  Flask Blueprints │ Lambda Handler │ Health Endpoints        │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER                         │
│  Use Cases │ Services │ DTOs │ Ports (Interfaces)           │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                      DOMAIN LAYER                            │
│  Entities │ Value Objects │ Domain Services │ Validators     │
└─────────────────────────────────────────────────────────────┘
                              ▲
┌─────────────────────────────────────────────────────────────┐
│                   INFRASTRUCTURE LAYER                       │
│  ML Models │ External Services │ Config │ Logging │ Metrics  │
└─────────────────────────────────────────────────────────────┘
```

## API Documentation

See [OpenAPI Specification](./openapi/kyc-api.yaml) for complete API documentation.

### Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Liveness check |
| `/ready` | GET | Readiness check |
| `/aadhaarfrontextract` | POST | Extract Aadhaar front data |
| `/aadhaarbackextract` | POST | Extract Aadhaar back data |
| `/aadhaarmasking` | POST | Mask Aadhaar number |
| `/panextract` | POST | Extract PAN card data |
| `/aadhaarfacematch` | POST | Face matching |
| `/getLogs` | GET | Download logs |

## Configuration

Configuration is managed via environment variables with secure defaults:

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | Deployment environment | `development` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `WORKERS` | Gunicorn workers | `2` |
| `THREADS` | Threads per worker | `6` |
| `REQUEST_TIMEOUT` | Request timeout (seconds) | `60` |
| `RATE_LIMIT_RPM` | Rate limit (requests/minute) | `60` |
| `MAX_IMAGE_SIZE_MB` | Max image size | `10` |

## Development

### Running Tests

```bash
# All tests
poetry run pytest

# Unit tests only
poetry run pytest tests/unit -v

# With coverage
poetry run pytest --cov=src/kyc_api --cov-report=html
```

### Code Quality

```bash
# Linting
poetry run ruff check src/ tests/

# Formatting
poetry run black src/ tests/

# Type checking
poetry run mypy src/

# Import boundary checking
poetry run lint-imports
```

### Pre-commit Hooks

```bash
# Install hooks
poetry run pre-commit install

# Run manually
poetry run pre-commit run --all-files
```

## License

Proprietary - All rights reserved

## Authors

- Sujeet Kumar
