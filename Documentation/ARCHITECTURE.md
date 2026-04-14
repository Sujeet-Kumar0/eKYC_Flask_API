# KYC-API Architecture Documentation

## Overview

The KYC-API has been modernized to follow Clean/Hexagonal Architecture principles, providing better separation of concerns, testability, and maintainability.

## Architecture Layers

### Layer Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        APP LAYER                                 │
│  Flask Blueprints │ Lambda Handler │ Health Endpoints            │
│  Location: src/kyc_api/app/                                      │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER                             │
│  Use Cases │ Services │ DTOs │ Ports (Interfaces)               │
│  Location: src/kyc_api/application/                              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      DOMAIN LAYER                                │
│  Entities │ Value Objects │ Domain Services │ Validators         │
│  Location: src/kyc_api/domain/                                   │
└─────────────────────────────────────────────────────────────────┘
                              ▲
                              │
┌─────────────────────────────────────────────────────────────────┐
│                   INFRASTRUCTURE LAYER                           │
│  ML Models │ External Services │ Config │ Logging │ Metrics      │
│  Location: src/kyc_api/infrastructure/                           │
└─────────────────────────────────────────────────────────────────┘
```

### Layer Responsibilities

| Layer | Responsibility | Dependencies |
|-------|---------------|--------------|
| **App** | HTTP handling, request/response formatting | Application |
| **Application** | Use case orchestration, business workflows | Domain |
| **Domain** | Business logic, entities, validation rules | None |
| **Infrastructure** | External services, ML models, persistence | Application (implements ports) |

### Dependency Rules

1. **Domain Layer**: No dependencies on other layers (pure business logic)
2. **Application Layer**: Depends only on Domain Layer
3. **Infrastructure Layer**: Implements interfaces defined in Application Layer
4. **App Layer**: Depends on Application Layer for use case execution

## Directory Structure

```
src/kyc_api/
├── domain/                   # Business Logic
│   ├── entities/             # Domain entities (Aadhaar, PAN, FaceMatch)
│   ├── value_objects/        # Immutable value types (AadhaarNumber, Address)
│   ├── validators/           # Validation logic (Verhoeff, PAN regex)
│   └── services/             # Domain services
│
├── application/              # Use Cases & Orchestration
│   ├── ports/                # Interface definitions (OCRPort, FaceMatchingPort)
│   ├── use_cases/            # Business workflows (ExtractAadhaarFront, MatchFaces)
│   ├── dto/                  # Data Transfer Objects (requests, responses)
│   └── services/             # Application services
│
├── infrastructure/           # External Integrations
│   ├── ml/                   # ML model adapters (YOLO, classification)
│   ├── ocr/                  # OCR adapters (GCP Vision)
│   ├── face_matching/        # Face matching adapters (DeepFace, Rekognition)
│   ├── external/             # External service adapters (address lookup)
│   ├── config/               # Configuration management
│   ├── logging/              # Structured logging
│   ├── metrics/              # Metrics emission
│   ├── memory/               # Memory management
│   └── security/             # Input sanitization
│
└── app/                      # HTTP Handlers
    ├── flask/                # Flask application
    │   ├── blueprints/       # Route handlers
    │   ├── middleware/       # Request processing
    │   └── schemas/          # Request/response schemas
    └── lambda_handler/       # AWS Lambda handler
```

## Key Components

### Singleton Services

The following services are implemented as thread-safe singletons:

| Service | Purpose | Location |
|---------|---------|----------|
| `ModelRegistry` | ML model loading and caching | `infrastructure/ml/model_registry.py` |
| `TextExtractorService` | OCR text extraction | `infrastructure/ocr/text_extractor.py` |
| `AddressLookupService` | Pincode lookup | `infrastructure/external/address_lookup.py` |

### Port Interfaces

Ports define contracts between Application and Infrastructure layers:

| Port | Purpose | Implementations |
|------|---------|-----------------|
| `OCRPort` | Text extraction | `GCPVisionAdapter` |
| `FaceMatchingPort` | Face comparison | `DeepFaceAdapter`, `AWSRekognitionAdapter` |
| `ClassificationPort` | Document classification | `ClassificationAdapter` |
| `SegmentationPort` | Document segmentation | `SegmentationAdapter` |
| `ObjectDetectionPort` | Field detection | `YOLODetector` |
| `AddressLookupPort` | Address lookup | `AddressLookupAdapter` |

### Use Cases

Each use case encapsulates a single business workflow:

| Use Case | Description |
|----------|-------------|
| `ExtractAadhaarFrontUseCase` | Extract data from Aadhaar front |
| `ExtractAadhaarBackUseCase` | Extract data from Aadhaar back |
| `ExtractPANUseCase` | Extract data from PAN card |
| `MatchFacesUseCase` | Compare faces between images |
| `MaskAadhaarUseCase` | Mask Aadhaar number on image |

## Request Flow

### Aadhaar Front Extraction

```
HTTP Request
    │
    ▼
Flask Blueprint (aadhaar_bp.py)
    │
    ▼
ExtractAadhaarFrontUseCase
    │
    ├──► ClassificationPort.classify()
    │         └── ClassificationAdapter
    │
    ├──► SegmentationPort.segment()
    │         └── SegmentationAdapter
    │
    ├──► ObjectDetectionPort.detect()
    │         └── YOLODetector
    │
    └──► OCRPort.extract_text()
              └── GCPVisionAdapter
    │
    ▼
Domain Validation (AadhaarValidator)
    │
    ▼
Response DTO
```

## Configuration

Configuration is managed via Pydantic Settings with environment variable overrides:

```python
# Key configuration options
ENVIRONMENT=production
LOG_LEVEL=INFO
WORKERS=2
THREADS=6
REQUEST_TIMEOUT=60
RATE_LIMIT_RPM=60
MAX_IMAGE_SIZE_MB=10
```

## Deployment Options

### Local Development

```bash
poetry run flask run --reload
```

### Docker

```bash
docker-compose -f docker/docker-compose.yml up
```

### AWS Lambda

```bash
cd infra && cdk deploy
```

## Observability

### Logging

- Structured JSON logging with correlation IDs
- Request-scoped context (request-id, client-id)
- Crash-safe file logging with rotation

### Metrics

- Request latency and status codes
- Memory usage per request
- Model inference times

### Health Checks

- `/health` - Liveness check
- `/ready` - Readiness check (models loaded, services ready)

## Security

### Input Validation

- SQL injection pattern detection
- XSS pattern detection
- Path traversal prevention
- Image format and size validation

### Rate Limiting

- Token bucket rate limiter
- Per-client rate limiting
- Configurable limits

### Secure Defaults

- CORS disabled by default
- Debug mode disabled by default
- Restrictive rate limits
