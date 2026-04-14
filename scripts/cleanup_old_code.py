#!/usr/bin/env python3
"""Script to clean up old code structure after migration to Clean Architecture.

WARNING: Run this script only after verifying the new architecture is working correctly.
This script will remove the old MVC-style code structure.

Usage:
    # Dry run (show what would be deleted)
    python scripts/cleanup_old_code.py --dry-run

    # Actually delete files
    python scripts/cleanup_old_code.py --execute
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

# Directories to remove (old MVC structure)
OLD_DIRECTORIES = [
    "app/blueprints",  # Old blueprints (replaced by src/kyc_api/app/flask/blueprints)
    "controllers",  # Old controllers (replaced by src/kyc_api/application/use_cases)
    "data_models",  # Old data models (replaced by src/kyc_api/application/dto)
    "models",  # Old models (replaced by src/kyc_api/infrastructure)
    "utils",  # Old utilities (replaced by src/kyc_api/infrastructure)
]

# Files to remove
OLD_FILES = [
    "app/__init__.py",
    "app/config.py",
    "app/cors.py",
    "app/errors.py",
    "logger.py",
    "loggertest.py",
    "setup.py",  # Old setup script (replaced by pyproject.toml)
]

# Files to keep (even in old directories)
KEEP_FILES = [
    "app/blueprints/__init__.py",  # May be needed for transition
]


def cleanup_old_code(dry_run: bool = True) -> None:
    """Remove old code structure.

    Args:
        dry_run: If True, only print what would be deleted without actually deleting.
    """
    root = Path(".")

    print("=" * 60)
    print("KYC-API Code Cleanup Script")
    print("=" * 60)
    print(f"Mode: {'DRY RUN' if dry_run else 'EXECUTE'}")
    print()

    # Remove old directories
    print("Directories to remove:")
    for dir_path in OLD_DIRECTORIES:
        full_path = root / dir_path
        if full_path.exists():
            print(f"  - {dir_path}")
            if not dry_run:
                shutil.rmtree(full_path)
                print(f"    DELETED: {dir_path}")
        else:
            print(f"  - {dir_path} (not found)")

    print()

    # Remove old files
    print("Files to remove:")
    for file_path in OLD_FILES:
        full_path = root / file_path
        if full_path.exists():
            print(f"  - {file_path}")
            if not dry_run:
                full_path.unlink()
                print(f"    DELETED: {file_path}")
        else:
            print(f"  - {file_path} (not found)")

    print()
    print("=" * 60)

    if dry_run:
        print("This was a DRY RUN. No files were deleted.")
        print("Run with --execute to actually delete files.")
    else:
        print("Cleanup complete!")
        print()
        print("Next steps:")
        print("1. Run tests to verify everything works: poetry run pytest")
        print("2. Run linting: poetry run ruff check src/")
        print("3. Commit the changes")


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Clean up old code structure after migration"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Show what would be deleted without actually deleting (default)",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually delete the files and directories",
    )

    args = parser.parse_args()

    # If --execute is specified, set dry_run to False
    dry_run = not args.execute

    cleanup_old_code(dry_run=dry_run)


if __name__ == "__main__":
    main()
