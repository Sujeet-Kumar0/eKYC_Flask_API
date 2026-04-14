"""Validate dependency compatibility before updates.

Requirement 1.5: Validate compatibility before accepting changes.
"""

import subprocess
import sys
from typing import Tuple


def check_dependency_compatibility() -> Tuple[bool, list[str]]:
    """Run Poetry's dependency resolver to check compatibility."""
    errors: list[str] = []

    # Check if poetry.lock is in sync with pyproject.toml
    result = subprocess.run(
        ["poetry", "check", "--lock"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        errors.append(f"Lock file out of sync: {result.stderr}")

    # Dry-run install to verify all dependencies resolve
    result = subprocess.run(
        ["poetry", "install", "--dry-run"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        errors.append(f"Dependency resolution failed: {result.stderr}")

    # Check for conflicting versions
    result = subprocess.run(
        ["poetry", "show", "--tree"],
        capture_output=True,
        text=True,
    )
    if "conflict" in result.stdout.lower():
        errors.append("Dependency conflicts detected in tree")

    return len(errors) == 0, errors


def main() -> int:
    """Entry point for dependency validation script."""
    success, errors = check_dependency_compatibility()
    if not success:
        print("Dependency validation failed:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("All dependency checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
