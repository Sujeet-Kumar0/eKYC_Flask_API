"""Property-based tests for architecture validation.

**Validates: Requirements 1.2, 1.4, 1.5, 5.1, 5.3, 5.6**

These tests verify that the architecture constraints are maintained,
specifically that business logic (use cases and domain) remains
completely decoupled from web framework concerns, and that use cases
use generated models from openapi_models package.
"""

import ast
import os
import re
from pathlib import Path
from typing import Set, List, Tuple

import pytest
from hypothesis import given, settings, strategies as st


# Web framework packages that should NOT be imported in use_cases or domain
FORBIDDEN_FRAMEWORK_PACKAGES = frozenset({
    "flask",
    "fastapi",
    "django",
    "starlette",
    "werkzeug",
})

# Request/Response type patterns that should come from openapi_models
REQUEST_RESPONSE_PATTERNS = [
    r".*Request$",
    r".*Response$",
    r".*Data$",  # Data models like AadhaarFrontData, PANData, etc.
]

# Forbidden DTO import patterns (deprecated custom DTOs)
FORBIDDEN_DTO_IMPORTS = frozenset({
    "kyc_api.application.dto",
})


def get_project_root() -> Path:
    """Get the project root directory."""
    # Navigate from tests/property/ to project root
    current = Path(__file__).resolve()
    # Go up to tests/, then to project root
    return current.parent.parent.parent


def find_python_files(directory: Path) -> list[Path]:
    """Find all Python files in a directory recursively.
    
    Args:
        directory: Directory to search
        
    Returns:
        List of Path objects for all .py files found
    """
    if not directory.exists():
        return []
    
    python_files = []
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith(".py"):
                python_files.append(Path(root) / file)
    
    return python_files


def extract_imports(file_path: Path) -> Set[str]:
    """Extract all import module names from a Python file.
    
    Args:
        file_path: Path to the Python file
        
    Returns:
        Set of top-level module names imported in the file
    """
    imports = set()
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()
        
        tree = ast.parse(source, filename=str(file_path))
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    # Get the top-level module name
                    top_level = alias.name.split(".")[0]
                    imports.add(top_level)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    # Get the top-level module name
                    top_level = node.module.split(".")[0]
                    imports.add(top_level)
    except SyntaxError:
        # If file has syntax errors, skip it
        pass
    
    return imports


def check_framework_isolation(file_path: Path) -> tuple[bool, Set[str]]:
    """Check if a file violates framework isolation.
    
    Args:
        file_path: Path to the Python file to check
        
    Returns:
        Tuple of (is_isolated, violating_imports)
        is_isolated is True if no framework imports found
        violating_imports contains the framework packages that were imported
    """
    imports = extract_imports(file_path)
    violations = imports & FORBIDDEN_FRAMEWORK_PACKAGES
    return len(violations) == 0, violations


def get_use_cases_files() -> list[Path]:
    """Get all Python files in the use_cases directory."""
    root = get_project_root()
    use_cases_dir = root / "src" / "kyc_api" / "application" / "use_cases"
    return find_python_files(use_cases_dir)


def get_domain_files() -> list[Path]:
    """Get all Python files in the domain directory."""
    root = get_project_root()
    domain_dir = root / "src" / "kyc_api" / "domain"
    return find_python_files(domain_dir)


def get_all_business_logic_files() -> list[Path]:
    """Get all Python files in use_cases and domain directories."""
    return get_use_cases_files() + get_domain_files()


class TestFrameworkIsolation:
    """Property-based tests for framework isolation.
    
    **Validates: Requirements 1.2, 1.4, 1.5**
    
    Property 1: Framework Isolation
    For any Python file in application/use_cases/ or domain/ directories,
    that file SHALL NOT contain any imports from web framework packages
    (flask, fastapi, django, starlette, werkzeug).
    """

    @pytest.fixture(scope="class")
    def business_logic_files(self) -> list[Path]:
        """Fixture providing all business logic files to test."""
        files = get_all_business_logic_files()
        # Ensure we have files to test
        assert len(files) > 0, "No Python files found in use_cases or domain directories"
        return files

    def test_use_cases_directory_exists(self):
        """Verify the use_cases directory exists and contains Python files."""
        files = get_use_cases_files()
        assert len(files) > 0, "No Python files found in use_cases directory"

    def test_domain_directory_exists(self):
        """Verify the domain directory exists and contains Python files."""
        files = get_domain_files()
        assert len(files) > 0, "No Python files found in domain directory"

    @given(file_index=st.integers(min_value=0))
    @settings(max_examples=100)
    def test_framework_isolation_property(self, file_index: int, business_logic_files: list[Path]):
        """
        Property 1: Framework Isolation
        
        **Validates: Requirements 1.2, 1.4, 1.5**
        
        For any Python file in application/use_cases/ or domain/ directories,
        that file SHALL NOT contain any imports from web framework packages
        (flask, fastapi, django, starlette, werkzeug).
        
        This property ensures that business logic remains completely decoupled
        from web framework concerns.
        """
        # Use modulo to select a file from the available files
        file_path = business_logic_files[file_index % len(business_logic_files)]
        
        is_isolated, violations = check_framework_isolation(file_path)
        
        assert is_isolated, (
            f"Framework isolation violated in {file_path.relative_to(get_project_root())}\n"
            f"Forbidden imports found: {violations}\n"
            f"Business logic (use_cases and domain) must not import web framework packages.\n"
            f"Requirements: 1.2 (Flask isolation), 1.4 (Use cases framework-free), "
            f"1.5 (Domain framework-agnostic)"
        )

    def test_all_use_cases_files_isolated(self):
        """
        Exhaustive test: Verify ALL use_cases files are framework-isolated.
        
        **Validates: Requirements 1.4**
        
        THE Use_Cases SHALL not import or depend on any web framework code.
        """
        files = get_use_cases_files()
        violations_report = []
        
        for file_path in files:
            is_isolated, violations = check_framework_isolation(file_path)
            if not is_isolated:
                relative_path = file_path.relative_to(get_project_root())
                violations_report.append(f"  - {relative_path}: imports {violations}")
        
        assert len(violations_report) == 0, (
            f"Framework isolation violated in use_cases:\n"
            + "\n".join(violations_report)
            + "\n\nRequirement 1.4: THE Use_Cases SHALL not import or depend on any web framework code."
        )

    def test_all_domain_files_isolated(self):
        """
        Exhaustive test: Verify ALL domain files are framework-isolated.
        
        **Validates: Requirements 1.5**
        
        THE Domain_Layer SHALL remain completely framework-agnostic.
        """
        files = get_domain_files()
        violations_report = []
        
        for file_path in files:
            is_isolated, violations = check_framework_isolation(file_path)
            if not is_isolated:
                relative_path = file_path.relative_to(get_project_root())
                violations_report.append(f"  - {relative_path}: imports {violations}")
        
        assert len(violations_report) == 0, (
            f"Framework isolation violated in domain:\n"
            + "\n".join(violations_report)
            + "\n\nRequirement 1.5: THE Domain_Layer SHALL remain completely framework-agnostic."
        )

    def test_forbidden_packages_list_is_comprehensive(self):
        """Verify the forbidden packages list includes all major web frameworks."""
        expected_frameworks = {"flask", "fastapi", "django", "starlette", "werkzeug"}
        assert FORBIDDEN_FRAMEWORK_PACKAGES == expected_frameworks, (
            f"Forbidden packages list should include: {expected_frameworks}"
        )


class TestImportExtraction:
    """Unit tests for the import extraction utility functions."""

    def test_extract_imports_from_simple_import(self, tmp_path: Path):
        """Test extraction of simple import statements."""
        test_file = tmp_path / "test_simple.py"
        test_file.write_text("import os\nimport sys\n")
        
        imports = extract_imports(test_file)
        
        assert "os" in imports
        assert "sys" in imports

    def test_extract_imports_from_from_import(self, tmp_path: Path):
        """Test extraction of from...import statements."""
        test_file = tmp_path / "test_from.py"
        test_file.write_text("from pathlib import Path\nfrom typing import List\n")
        
        imports = extract_imports(test_file)
        
        assert "pathlib" in imports
        assert "typing" in imports

    def test_extract_imports_nested_module(self, tmp_path: Path):
        """Test extraction of nested module imports."""
        test_file = tmp_path / "test_nested.py"
        test_file.write_text("from flask.blueprints import Blueprint\n")
        
        imports = extract_imports(test_file)
        
        # Should extract top-level module name
        assert "flask" in imports

    def test_check_framework_isolation_clean_file(self, tmp_path: Path):
        """Test that clean files pass isolation check."""
        test_file = tmp_path / "test_clean.py"
        test_file.write_text("import os\nfrom typing import List\n")
        
        is_isolated, violations = check_framework_isolation(test_file)
        
        assert is_isolated is True
        assert len(violations) == 0

    def test_check_framework_isolation_flask_violation(self, tmp_path: Path):
        """Test that Flask imports are detected as violations."""
        test_file = tmp_path / "test_flask.py"
        test_file.write_text("from flask import Flask\n")
        
        is_isolated, violations = check_framework_isolation(test_file)
        
        assert is_isolated is False
        assert "flask" in violations

    def test_check_framework_isolation_fastapi_violation(self, tmp_path: Path):
        """Test that FastAPI imports are detected as violations."""
        test_file = tmp_path / "test_fastapi.py"
        test_file.write_text("from fastapi import FastAPI\n")
        
        is_isolated, violations = check_framework_isolation(test_file)
        
        assert is_isolated is False
        assert "fastapi" in violations

    def test_check_framework_isolation_django_violation(self, tmp_path: Path):
        """Test that Django imports are detected as violations."""
        test_file = tmp_path / "test_django.py"
        test_file.write_text("from django.http import HttpResponse\n")
        
        is_isolated, violations = check_framework_isolation(test_file)
        
        assert is_isolated is False
        assert "django" in violations

    def test_check_framework_isolation_starlette_violation(self, tmp_path: Path):
        """Test that Starlette imports are detected as violations."""
        test_file = tmp_path / "test_starlette.py"
        test_file.write_text("from starlette.requests import Request\n")
        
        is_isolated, violations = check_framework_isolation(test_file)
        
        assert is_isolated is False
        assert "starlette" in violations

    def test_check_framework_isolation_werkzeug_violation(self, tmp_path: Path):
        """Test that Werkzeug imports are detected as violations."""
        test_file = tmp_path / "test_werkzeug.py"
        test_file.write_text("from werkzeug.exceptions import HTTPException\n")
        
        is_isolated, violations = check_framework_isolation(test_file)
        
        assert is_isolated is False
        assert "werkzeug" in violations

    def test_check_framework_isolation_multiple_violations(self, tmp_path: Path):
        """Test detection of multiple framework violations."""
        test_file = tmp_path / "test_multiple.py"
        test_file.write_text("from flask import Flask\nfrom fastapi import FastAPI\n")
        
        is_isolated, violations = check_framework_isolation(test_file)
        
        assert is_isolated is False
        assert "flask" in violations
        assert "fastapi" in violations


# ============================================================================
# Property 5: Generated Models Usage
# ============================================================================


def extract_detailed_imports(file_path: Path) -> List[Tuple[str, str, List[str]]]:
    """Extract detailed import information from a Python file.
    
    Args:
        file_path: Path to the Python file
        
    Returns:
        List of tuples: (import_type, module_path, imported_names)
        - import_type: "import" or "from"
        - module_path: Full module path (e.g., "openapi_models" or "kyc_api.application.dto")
        - imported_names: List of names imported (e.g., ["ImageRequest", "AadhaarFrontResponse"])
    """
    imports = []
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()
        
        tree = ast.parse(source, filename=str(file_path))
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(("import", alias.name, [alias.name.split(".")[-1]]))
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    names = [alias.name for alias in node.names]
                    imports.append(("from", node.module, names))
    except SyntaxError:
        # If file has syntax errors, skip it
        pass
    
    return imports


def is_request_response_type(name: str) -> bool:
    """Check if a name matches request/response type patterns.
    
    Args:
        name: The imported name to check
        
    Returns:
        True if the name matches a request/response pattern
    """
    for pattern in REQUEST_RESPONSE_PATTERNS:
        if re.match(pattern, name):
            return True
    return False


def check_generated_models_usage(file_path: Path) -> Tuple[bool, List[str], List[str]]:
    """Check if a file uses generated models correctly.
    
    Args:
        file_path: Path to the Python file to check
        
    Returns:
        Tuple of (is_compliant, correct_imports, violations)
        - is_compliant: True if all request/response imports come from openapi_models
        - correct_imports: List of correctly imported types from openapi_models
        - violations: List of violation descriptions
    """
    imports = extract_detailed_imports(file_path)
    correct_imports = []
    violations = []
    
    for import_type, module_path, names in imports:
        # Check for forbidden DTO imports
        for forbidden in FORBIDDEN_DTO_IMPORTS:
            if module_path.startswith(forbidden):
                # Check if any request/response types are imported from forbidden module
                req_resp_names = [n for n in names if is_request_response_type(n)]
                if req_resp_names:
                    violations.append(
                        f"Imports {req_resp_names} from deprecated '{module_path}' "
                        f"instead of 'openapi_models'"
                    )
        
        # Track correct imports from openapi_models
        if module_path == "openapi_models" or module_path.startswith("openapi_models."):
            req_resp_names = [n for n in names if is_request_response_type(n)]
            correct_imports.extend(req_resp_names)
    
    is_compliant = len(violations) == 0
    return is_compliant, correct_imports, violations


def get_use_cases_files_with_imports() -> List[Tuple[Path, List[str]]]:
    """Get use case files that import request/response types.
    
    Returns:
        List of tuples: (file_path, imported_request_response_types)
    """
    files = get_use_cases_files()
    result = []
    
    for file_path in files:
        imports = extract_detailed_imports(file_path)
        req_resp_types = []
        
        for _, module_path, names in imports:
            for name in names:
                if is_request_response_type(name):
                    req_resp_types.append(f"{module_path}.{name}")
        
        if req_resp_types:
            result.append((file_path, req_resp_types))
    
    return result


class TestGeneratedModelsUsage:
    """Property-based tests for generated models usage.
    
    **Validates: Requirements 5.1, 5.3, 5.6**
    
    Property 5: Generated Models Usage
    For any Python file in application/use_cases/ that imports request/response types,
    those imports SHALL come from openapi_models package, NOT from custom DTO files
    in application/dto/.
    """

    @pytest.fixture(scope="class")
    def use_cases_files(self) -> List[Path]:
        """Fixture providing all use case files to test."""
        files = get_use_cases_files()
        # Filter out __init__.py files as they typically don't have business logic
        files = [f for f in files if f.name != "__init__.py"]
        assert len(files) > 0, "No Python files found in use_cases directory"
        return files

    @pytest.fixture(scope="class")
    def use_cases_with_imports(self) -> List[Tuple[Path, List[str]]]:
        """Fixture providing use case files that have request/response imports."""
        files_with_imports = get_use_cases_files_with_imports()
        # Filter out __init__.py files
        files_with_imports = [(f, i) for f, i in files_with_imports if f.name != "__init__.py"]
        return files_with_imports

    def test_use_cases_have_request_response_imports(self, use_cases_with_imports):
        """Verify that use cases actually import request/response types.
        
        This is a sanity check to ensure we have files to test.
        """
        assert len(use_cases_with_imports) > 0, (
            "No use case files found with request/response type imports. "
            "This test requires use cases that import request/response types."
        )

    @given(file_index=st.integers(min_value=0))
    @settings(max_examples=100)
    def test_generated_models_usage_property(self, file_index: int, use_cases_files: List[Path]):
        """
        Property 5: Generated Models Usage
        
        **Validates: Requirements 5.1, 5.3, 5.6**
        
        For any Python file in application/use_cases/ that imports request/response types,
        those imports SHALL come from openapi_models package, NOT from custom DTO files
        in application/dto/.
        
        This property ensures that use cases use the generated models from openapi_models
        package, maintaining a single source of truth for API contracts.
        """
        # Use modulo to select a file from the available files
        file_path = use_cases_files[file_index % len(use_cases_files)]
        
        is_compliant, correct_imports, violations = check_generated_models_usage(file_path)
        
        assert is_compliant, (
            f"Generated models usage violated in {file_path.relative_to(get_project_root())}\n"
            f"Violations:\n"
            + "\n".join(f"  - {v}" for v in violations)
            + f"\n\nCorrect imports from openapi_models: {correct_imports}\n"
            f"Requirements: 5.1 (Use generated models), 5.3 (Import from openapi_models), "
            f"5.6 (Flask blueprints use generated models)"
        )

    def test_all_use_cases_use_generated_models(self, use_cases_files: List[Path]):
        """
        Exhaustive test: Verify ALL use_cases files use generated models correctly.
        
        **Validates: Requirements 5.1, 5.3**
        
        THE Use_Cases SHALL use generated models from openapi_models for request/response types.
        THE Application_Layer SHALL import models from openapi_models.
        """
        violations_report = []
        compliant_files = []
        
        for file_path in use_cases_files:
            is_compliant, correct_imports, violations = check_generated_models_usage(file_path)
            relative_path = file_path.relative_to(get_project_root())
            
            if not is_compliant:
                violations_report.append(f"  - {relative_path}:")
                for v in violations:
                    violations_report.append(f"      {v}")
            elif correct_imports:
                compliant_files.append(f"  - {relative_path}: {correct_imports}")
        
        assert len(violations_report) == 0, (
            f"Generated models usage violated in use_cases:\n"
            + "\n".join(violations_report)
            + "\n\nRequirement 5.1: THE Use_Cases SHALL use generated models from openapi_models.\n"
            + "Requirement 5.3: THE Application_Layer SHALL import models from openapi_models."
        )

    def test_no_dto_imports_in_use_cases(self, use_cases_files: List[Path]):
        """
        Verify no use case imports from deprecated kyc_api.application.dto.
        
        **Validates: Requirements 5.2**
        
        THE Custom_DTOs in src/kyc_api/application/dto/ SHALL be deprecated and removed.
        """
        dto_imports_found = []
        
        for file_path in use_cases_files:
            imports = extract_detailed_imports(file_path)
            relative_path = file_path.relative_to(get_project_root())
            
            for _, module_path, names in imports:
                for forbidden in FORBIDDEN_DTO_IMPORTS:
                    if module_path.startswith(forbidden):
                        dto_imports_found.append(
                            f"  - {relative_path}: imports {names} from '{module_path}'"
                        )
        
        assert len(dto_imports_found) == 0, (
            f"Deprecated DTO imports found in use_cases:\n"
            + "\n".join(dto_imports_found)
            + "\n\nRequirement 5.2: THE Custom_DTOs in application/dto/ SHALL be deprecated and removed."
        )


class TestGeneratedModelsUtilities:
    """Unit tests for the generated models usage utility functions."""

    def test_is_request_response_type_request(self):
        """Test detection of Request types."""
        assert is_request_response_type("ImageRequest") is True
        assert is_request_response_type("FaceMatchRequest") is True
        assert is_request_response_type("AadhaarFrontRequest") is True

    def test_is_request_response_type_response(self):
        """Test detection of Response types."""
        assert is_request_response_type("AadhaarFrontResponse") is True
        assert is_request_response_type("PANResponse") is True
        assert is_request_response_type("FaceMatchResponse") is True
        assert is_request_response_type("ErrorResponse") is True

    def test_is_request_response_type_data(self):
        """Test detection of Data types."""
        assert is_request_response_type("AadhaarFrontData") is True
        assert is_request_response_type("PANData") is True
        assert is_request_response_type("FaceMatchData") is True

    def test_is_request_response_type_non_matching(self):
        """Test that non-matching types return False."""
        assert is_request_response_type("Path") is False
        assert is_request_response_type("Optional") is False
        assert is_request_response_type("logging") is False
        assert is_request_response_type("AadhaarValidator") is False

    def test_extract_detailed_imports_from_import(self, tmp_path: Path):
        """Test extraction of regular import statements."""
        test_file = tmp_path / "test_import.py"
        test_file.write_text("import os\nimport sys.path\n")
        
        imports = extract_detailed_imports(test_file)
        
        assert ("import", "os", ["os"]) in imports
        assert ("import", "sys.path", ["path"]) in imports

    def test_extract_detailed_imports_from_from_import(self, tmp_path: Path):
        """Test extraction of from...import statements."""
        test_file = tmp_path / "test_from.py"
        test_file.write_text(
            "from openapi_models import ImageRequest, AadhaarFrontResponse\n"
            "from typing import Optional, List\n"
        )
        
        imports = extract_detailed_imports(test_file)
        
        assert ("from", "openapi_models", ["ImageRequest", "AadhaarFrontResponse"]) in imports
        assert ("from", "typing", ["Optional", "List"]) in imports

    def test_check_generated_models_usage_compliant(self, tmp_path: Path):
        """Test that compliant files pass the check."""
        test_file = tmp_path / "test_compliant.py"
        test_file.write_text(
            "from openapi_models import ImageRequest, AadhaarFrontResponse\n"
            "from typing import Optional\n"
        )
        
        is_compliant, correct_imports, violations = check_generated_models_usage(test_file)
        
        assert is_compliant is True
        assert "ImageRequest" in correct_imports
        assert "AadhaarFrontResponse" in correct_imports
        assert len(violations) == 0

    def test_check_generated_models_usage_violation(self, tmp_path: Path):
        """Test that DTO imports are detected as violations."""
        test_file = tmp_path / "test_violation.py"
        test_file.write_text(
            "from kyc_api.application.dto.requests import ImageRequest\n"
            "from kyc_api.application.dto.responses import AadhaarFrontResponse\n"
        )
        
        is_compliant, correct_imports, violations = check_generated_models_usage(test_file)
        
        assert is_compliant is False
        assert len(violations) == 2
        assert any("ImageRequest" in v for v in violations)
        assert any("AadhaarFrontResponse" in v for v in violations)

    def test_check_generated_models_usage_mixed(self, tmp_path: Path):
        """Test detection of mixed correct and incorrect imports."""
        test_file = tmp_path / "test_mixed.py"
        test_file.write_text(
            "from openapi_models import ImageRequest\n"
            "from kyc_api.application.dto.responses import AadhaarFrontResponse\n"
        )
        
        is_compliant, correct_imports, violations = check_generated_models_usage(test_file)
        
        assert is_compliant is False
        assert "ImageRequest" in correct_imports
        assert len(violations) == 1
        assert any("AadhaarFrontResponse" in v for v in violations)

    def test_check_generated_models_usage_no_request_response(self, tmp_path: Path):
        """Test that files without request/response imports pass."""
        test_file = tmp_path / "test_no_req_resp.py"
        test_file.write_text(
            "import os\n"
            "from typing import Optional\n"
            "from pathlib import Path\n"
        )
        
        is_compliant, correct_imports, violations = check_generated_models_usage(test_file)
        
        assert is_compliant is True
        assert len(correct_imports) == 0
        assert len(violations) == 0
