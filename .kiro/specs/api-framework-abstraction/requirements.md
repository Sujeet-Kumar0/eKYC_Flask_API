# Requirements: API Framework Abstraction

## Introduction

This document specifies requirements for additional modernization features not covered in the project-modernization spec. These include API framework abstraction for easy framework swapping, IDE run configuration completion, and enhanced Android-style log formatting.

## Scope

### In Scope
- API framework abstraction layer enabling Flask/FastAPI/Django swapping
- OpenAPI Generator integration for client/server code generation
- IntelliJ IDEA run configuration templates completion
- Enhanced log format matching Android logcat style

### Out of Scope
- ML model changes
- New API endpoints
- Database changes

## Glossary

| Term | Definition |
|------|------------|
| OpenAPI Generator | Tool for generating API client libraries, server stubs, and documentation from OpenAPI specs |
| Framework Abstraction | Design pattern allowing swapping of web frameworks without changing business logic |
| Run Configuration | IDE settings for executing/debugging applications |
| Logcat | Android logging system format |
| Clean Architecture | Software design pattern separating concerns into layers (domain, application, infrastructure) |
| Port | Interface defining how external systems interact with the application core |

## Requirements

### Requirement 1: API Framework Abstraction Layer

**User Story:** As a developer, I want the API framework to be easily replaceable, so that I can swap Flask for FastAPI or Django without rewriting business logic.

#### Acceptance Criteria

- 1.1: THE Architecture SHALL define a framework-agnostic application interface (ports) that web frameworks implement
- 1.2: THE Architecture SHALL isolate all Flask-specific code in the `app/flask/` directory
- 1.3: WHEN a new framework is added, THE Developer SHALL only need to implement the app layer adapters
- 1.4: THE Use_Cases SHALL not import or depend on any web framework code
- 1.5: THE Domain_Layer SHALL remain completely framework-agnostic
- 1.6: THE System SHALL support adding FastAPI as an alternative framework without modifying use cases

---

### Requirement 2: OpenAPI Generator Integration

**User Story:** As a developer, I want to use OpenAPI Generator to generate client SDKs and server stubs, so that API contracts are enforced and client code stays synchronized.

#### Acceptance Criteria

- 2.1: THE Build_System SHALL use only OpenAPI Generator CLI (https://github.com/OpenAPITools/openapi-generator) for all code generation
- 2.2: THE Build_System SHALL provide a shell script (`scripts/generate_openapi.sh`) to run OpenAPI Generator
- 2.3: THE Generated_Code SHALL be output to the `gen/` directory
- 2.4: THE OpenAPI_Spec (`openapi/kyc-api.yaml`) SHALL be the single source of truth for API contracts
- 2.5: WHEN the OpenAPI spec changes, THE Developer SHALL regenerate client code using the provided script
- 2.6: THE Documentation SHALL include instructions for running OpenAPI Generator with custom templates
- 2.7: THE Build_System SHALL NOT use `datamodel-codegen` or other Python-based code generators
- 2.8: THE Poetry_Scripts SHALL NOT include model generation commands (use shell script instead)

---

### Requirement 3: IDE Run Configuration Templates

**User Story:** As a developer, I want complete IntelliJ IDEA run configurations, so that I can quickly run and debug the application.

#### Acceptance Criteria

- 3.1: THE Run_Configuration SHALL include a Flask development server configuration with proper settings
- 3.2: THE Run_Configuration SHALL specify the correct Python interpreter (Poetry environment)
- 3.3: THE Run_Configuration SHALL set appropriate environment variables for development
- 3.4: THE Run_Configuration SHALL configure the working directory correctly
- 3.5: THE Run_Configuration SHALL include a pytest configuration for running tests
- 3.6: THE Run_Configuration SHALL include a Gunicorn configuration for production-like local testing

---

### Requirement 4: Enhanced Log Format (Android Logcat Style)

**User Story:** As a developer, I want logs formatted similar to Android logcat, so that logs are compact, scannable, and include process/thread context.

#### Acceptance Criteria

- 4.1: THE Logger SHALL format logs as: `TIMESTAMP PID-TID TAG CONTEXT LEVEL MESSAGE`
- 4.2: THE Timestamp SHALL be formatted as `YYYY-MM-DD HH:MM:SS.mmm` (millisecond precision)
- 4.3: THE Logger SHALL include process ID (PID) and thread ID (TID) separated by hyphen
- 4.4: THE Tag SHALL be a fixed-width field (e.g., 20 chars) containing the logger name/component
- 4.5: THE Context SHALL include application context identifier (e.g., module.class.method)
- 4.6: THE Level SHALL be a single character: D(ebug), I(nfo), W(arning), E(rror), C(ritical)
- 4.7: THE Message SHALL include any contextual prefix (e.g., correlation ID) followed by the log message
- 4.8: WHEN format_type is "logcat", THE Logger SHALL use this compact format instead of JSON
- 4.9: THE Logger SHALL support configurable tag width and context width

---

### Requirement 5: Use Generated Models in Application Layer

**User Story:** As a developer, I want the application layer to use OpenAPI-generated models, so that API contracts are enforced throughout the codebase and there's a single source of truth for data structures.

#### Acceptance Criteria

- 5.1: THE Use_Cases SHALL use generated models from `gen/openapi_client/models/` for request/response types
- 5.2: THE Custom_DTOs in `src/kyc_api/application/dto/` SHALL be deprecated and removed
- 5.3: THE Application_Layer SHALL import models from `gen/openapi_client/models/` or a re-export module
- 5.4: WHEN image source detection is needed (base64 vs URL), THE Infrastructure_Layer SHALL provide a utility function
- 5.5: THE Generated_Models SHALL be treated as immutable API contracts
- 5.6: THE Flask_Blueprints SHALL convert HTTP requests directly to generated model instances

---