# Implementation Plan: API Framework Abstraction

## Overview

This implementation plan covers the API framework abstraction layer, migration from custom DTOs to OpenAPI-generated models, cleanup of deprecated code generation scripts, completion of IDE run configurations, and property-based testing for correctness validation.

## Tasks

- [x] 1. Clean up deprecated code generation infrastructure
  - [x] 1.1 Remove `scripts/generate_models.py` file
    - Delete the datamodel-codegen based script
    - _Requirements: 2.7_
  
  - [x] 1.2 Remove `generate-models` script entry from `pyproject.toml`
    - Remove the entry from `[tool.poetry.scripts]` section
    - _Requirements: 2.8_

- [x] 2. Verify OpenAPI Generator setup
  - [x] 2.1 Verify `scripts/generate_openapi.sh` is executable and functional
    - Ensure script generates models to `gen/` directory
    - Verify `openapi_models` package is available for import
    - _Requirements: 2.1, 2.2, 2.3, 2.4_
  
  - [x] 2.2 Add documentation for OpenAPI Generator usage
    - Document how to run generator with custom templates
    - _Requirements: 2.6_

- [x] 3. Checkpoint - Verify infrastructure cleanup
  - Ensure deprecated scripts are removed
  - Verify OpenAPI Generator produces valid models
  - Ask the user if questions arise

- [x] 4. Update application ports to use generated models
  - [x] 4.1 Update `app_port.py` type hints
    - Replace DTO type hints with `openapi_models` types
    - Ensure ApplicationPort protocol uses generated models
    - _Requirements: 1.1, 5.1_

- [x] 5. Migrate use cases to generated models
  - [x] 5.1 Update `extract_aadhaar_front.py` to use `openapi_models`
    - Replace imports from `kyc_api.application.dto` with `openapi_models`
    - Update type hints and function signatures
    - _Requirements: 5.1, 5.3_
  
  - [x] 5.2 Update `extract_aadhaar_back.py` to use `openapi_models`
    - Replace imports from `kyc_api.application.dto` with `openapi_models`
    - Update type hints and function signatures
    - _Requirements: 5.1, 5.3_
  
  - [x] 5.3 Update `extract_pan.py` to use `openapi_models`
    - Replace imports from `kyc_api.application.dto` with `openapi_models`
    - Update type hints and function signatures
    - _Requirements: 5.1, 5.3_
  
  - [x] 5.4 Update `match_faces.py` to use `openapi_models`
    - Replace imports from `kyc_api.application.dto` with `openapi_models`
    - Update type hints and function signatures
    - _Requirements: 5.1, 5.3_
  
  - [x] 5.5 Update `mask_aadhaar.py` to use `openapi_models`
    - Replace imports from `kyc_api.application.dto` with `openapi_models`
    - Update type hints and function signatures
    - _Requirements: 5.1, 5.3_

- [x] 6. Update Flask blueprints to use generated models
  - [x] 6.1 Update Flask blueprints to convert HTTP requests to generated models
    - Update all blueprint files in `app/flask/blueprints/`
    - Ensure direct conversion from HTTP requests to `openapi_models` instances
    - _Requirements: 5.6_

- [x] 7. Checkpoint - Verify model migrations
  - Ensure all tests pass
  - Verify use cases and blueprints use generated models
  - Ask the user if questions arise

- [x] 8. Remove deprecated custom DTOs
  - [x] 8.1 Delete `src/kyc_api/application/dto/` directory
    - Remove `requests.py`, `responses.py`, and `__init__.py`
    - Verify no remaining imports from `kyc_api.application.dto`
    - _Requirements: 5.2_

- [x] 9. Create missing IDE run configuration
  - [x] 9.1 Create `.run/Pytest.run.xml` for IntelliJ
    - Configure pytest with Poetry interpreter
    - Set appropriate working directory and environment variables
    - _Requirements: 3.2, 3.3, 3.4, 3.5_

- [x] 10. Checkpoint - Verify all core changes
  - Ensure all tests pass
  - Verify no imports from `kyc_api.application.dto` remain in codebase
  - Ask the user if questions arise

- [x] 11. Write property tests for architecture validation
  - [x] 11.1 Write property test for framework isolation
    - **Property 1: Framework Isolation**
    - *For any* Python file in `application/use_cases/` or `domain/` directories, that file SHALL NOT contain any imports from web framework packages
    - **Validates: Requirements 1.2, 1.4, 1.5**
  
  - [x] 11.2 Write property test for generated models usage
    - **Property 5: Generated Models Usage**
    - *For any* Python file in `application/use_cases/` that imports request/response types, those imports SHALL come from `openapi_models` package
    - **Validates: Requirements 5.1, 5.3, 5.6**

- [x] 12. Write property tests for logcat formatter
  - [x] 12.1 Write property test for log format consistency
    - **Property 2: Log Format Consistency**
    - *For any* log record formatted by LogcatFormatter, the output string SHALL match the pattern with timestamp, PID-TID, tag, context, level, and message
    - **Validates: Requirements 4.1, 4.2, 4.3, 4.6, 4.7**
  
  - [x] 12.2 Write property test for configurable field widths
    - **Property 3: Configurable Log Field Widths**
    - *For any* LogcatConfig with custom `tag_width` and `context_width` values, the LogcatFormatter SHALL produce output where fields match configured widths
    - **Validates: Requirements 4.4, 4.5, 4.9**
  
  - [x] 12.3 Write property test for level character mapping
    - **Property 4: Level Character Mapping**
    - *For any* log level in {DEBUG, INFO, WARNING, ERROR, CRITICAL}, the LogcatFormatter SHALL map it to exactly one character in {D, I, W, E, C}
    - **Validates: Requirements 4.6**

- [x] 13. Final checkpoint - Verify all changes complete
  - Ensure all tests pass including property tests
  - Verify architecture constraints are enforced
  - Ask the user if questions arise

## Notes

- All tasks are required for comprehensive implementation
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties
- The migration should be done incrementally to catch issues early
- Use Hypothesis library for property-based testing (minimum 100 iterations per test)
