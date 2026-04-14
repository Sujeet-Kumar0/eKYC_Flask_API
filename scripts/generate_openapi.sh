#!/bin/bash
# OpenAPI Generator Script
# Requirements: 2.1, 2.2 - OpenAPI Generator integration
#
# This script generates Python client SDK from the OpenAPI specification.
# It supports both local openapi-generator-cli and Docker-based generation.
#
# Usage:
#   ./scripts/generate_openapi.sh [options]
#
# Options:
#   --generator, -g    Generator type (default: python)
#   --output, -o       Output directory (default: gen)
#   --docker           Use Docker instead of local CLI
#   --help, -h         Show this help message
#
# Examples:
#   ./scripts/generate_openapi.sh
#   ./scripts/generate_openapi.sh -g python-pydantic-v1 -o gen-pydantic
#   ./scripts/generate_openapi.sh --docker

set -e

# Default configuration
GENERATOR="python"
INPUT_SPEC="openapi/kyc-api.yaml"
OUTPUT_DIR="openapi_models"
USE_DOCKER=false
OPENAPI_GENERATOR_VERSION="7.7.0"

# Additional properties for Python generator
ADDITIONAL_PROPERTIES="packageName=openapi_models,projectName=kyc-api-client,packageVersion=1.0.0"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -g|--generator)
            GENERATOR="$2"
            shift 2
            ;;
        -o|--output)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --docker)
            USE_DOCKER=true
            shift
            ;;
        -h|--help)
            echo "OpenAPI Generator Script"
            echo ""
            echo "Usage: ./scripts/generate_openapi.sh [options]"
            echo ""
            echo "Options:"
            echo "  -g, --generator    Generator type (default: python)"
            echo "  -o, --output       Output directory (default: openapi_models)"
            echo "  --docker           Use Docker instead of local CLI"
            echo "  -h, --help         Show this help message"
            echo ""
            echo "Available generators: python, python-pydantic-v1, python-fastapi"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Get project root directory
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== OpenAPI Generator ==="
echo "Generator: $GENERATOR"
echo "Input: $INPUT_SPEC"
echo "Output: $OUTPUT_DIR"
echo ""

# Check if input spec exists
if [[ ! -f "$PROJECT_ROOT/$INPUT_SPEC" ]]; then
    echo "Error: OpenAPI spec not found at $PROJECT_ROOT/$INPUT_SPEC"
    exit 1
fi

# Generate code
if [[ "$USE_DOCKER" == true ]]; then
    echo "Using Docker for code generation..."
    docker run --rm \
        -v "$PROJECT_ROOT:/local" \
        openapitools/openapi-generator-cli:v${OPENAPI_GENERATOR_VERSION} generate \
        -g "$GENERATOR" \
        -i "/local/$INPUT_SPEC" \
        -o "/local/$OUTPUT_DIR" \
        --additional-properties="$ADDITIONAL_PROPERTIES"
else
    # Try to find openapi-generator-cli
    if command -v openapi-generator-cli &> /dev/null; then
        echo "Using openapi-generator-cli..."
        openapi-generator-cli generate \
            -g "$GENERATOR" \
            -i "$PROJECT_ROOT/$INPUT_SPEC" \
            -o "$PROJECT_ROOT/$OUTPUT_DIR" \
            --additional-properties="$ADDITIONAL_PROPERTIES"
    elif command -v java &> /dev/null; then
        # Check for JAR in common locations
        JAR_LOCATIONS=(
            "$HOME/.local/share/openapi-generator/openapi-generator-cli.jar"
            "$HOME/Library/Caches/JetBrains/*/openapi/codegen/*/openapi-generator-cli-*.jar"
            "/usr/local/share/openapi-generator/openapi-generator-cli.jar"
        )
        
        JAR_PATH=""
        for pattern in "${JAR_LOCATIONS[@]}"; do
            for jar in $pattern; do
                if [[ -f "$jar" ]]; then
                    JAR_PATH="$jar"
                    break 2
                fi
            done
        done
        
        if [[ -n "$JAR_PATH" ]]; then
            echo "Using JAR at: $JAR_PATH"
            java -jar "$JAR_PATH" generate \
                -g "$GENERATOR" \
                -i "$PROJECT_ROOT/$INPUT_SPEC" \
                -o "$PROJECT_ROOT/$OUTPUT_DIR" \
                --additional-properties="$ADDITIONAL_PROPERTIES"
        else
            echo "Error: openapi-generator-cli not found."
            echo "Install options:"
            echo "  1. npm install @openapitools/openapi-generator-cli -g"
            echo "  2. brew install openapi-generator"
            echo "  3. Use --docker flag to run via Docker"
            exit 1
        fi
    else
        echo "Error: Neither openapi-generator-cli nor Java found."
        echo "Use --docker flag to run via Docker."
        exit 1
    fi
fi

echo ""
echo "=== Generation Complete ==="
echo "Output written to: $PROJECT_ROOT/$OUTPUT_DIR"
