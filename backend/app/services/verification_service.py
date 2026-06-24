"""Verification service — post-patch parse validation and test discovery."""
from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path
from typing import Optional

from app.utils.logging import get_logger

logger = get_logger(__name__)


def verify_python_parse(file_path: str | Path, source: Optional[str] = None) -> tuple[bool, str]:
    """
    Verify that a Python file (or source string) parses without errors.

    Args:
        file_path: Path to the Python file (used for error messages).
        source: Optional source string to verify. If None, reads from file_path.

    Returns:
        Tuple of (passed: bool, message: str).
    """
    path = Path(file_path)
    try:
        if source is None:
            source = path.read_text(encoding="utf-8", errors="replace")
        ast.parse(source)
        return True, "OK"
    except SyntaxError as e:
        return False, f"SyntaxError at line {e.lineno}: {e.msg}"
    except Exception as e:
        return False, str(e)


def discover_and_run_tests(repo_root: str | Path, timeout: int = 60) -> tuple[bool, str]:
    """
    Attempt lightweight test discovery in the repository.

    Only runs `pytest --collect-only --quiet` if pytest is available and tests exist.
    Does NOT run the tests themselves — just validates they can be collected.

    Args:
        repo_root: Absolute path to the repository root.
        timeout: Maximum seconds to wait for test discovery.

    Returns:
        Tuple of (passed: bool, output: str).
    """
    repo_root = Path(repo_root)

    # Check if pytest is available
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            return True, "pytest not available — skipping test discovery"
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return True, "pytest not available — skipping test discovery"

    # Check if any test files exist
    test_files = list(repo_root.rglob("test_*.py")) + list(repo_root.rglob("*_test.py"))
    if not test_files:
        return True, "No test files found — skipping test discovery"

    logger.info("Running pytest collection", tests=len(test_files))

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "--quiet", "--no-header"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        passed = result.returncode == 0
        output = (result.stdout + result.stderr)[:2000]
        return passed, output
    except subprocess.TimeoutExpired:
        return False, f"Test discovery timed out after {timeout}s"
    except Exception as e:
        return False, str(e)


def verify_all_patched_files(patched_files: list[str]) -> list[dict]:
    """
    Verify parse integrity of all patched Python files.

    Args:
        patched_files: List of absolute file paths that were modified.

    Returns:
        List of dicts with keys: file_path, passed, message.
    """
    results = []
    for file_path in patched_files:
        if not file_path.endswith(".py"):
            continue
        passed, message = verify_python_parse(file_path)
        results.append({
            "file_path": file_path,
            "passed": passed,
            "message": message,
        })
        if not passed:
            logger.error("Parse verification FAILED", file=file_path, error=message)
        else:
            logger.info("Parse verification OK", file=file_path)
    return results
