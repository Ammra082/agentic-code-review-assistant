"""
File filtering logic — determines which files to analyze and which to skip.
Applies conservative exclusion rules to protect sensitive and generated files.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.utils.config import settings

# ──────────────────────────────────────────────────────────────────────────────
# Exclusion Rules
# ──────────────────────────────────────────────────────────────────────────────

EXCLUDED_DIRS: frozenset[str] = frozenset(
    {
        "node_modules",
        "venv",
        ".venv",
        "env",
        ".env",
        ".git",
        "dist",
        "build",
        "coverage",
        ".next",
        "__pycache__",
        ".tox",
        ".mypy_cache",
        ".pytest_cache",
        ".cache",
        ".ruff_cache",
        "site-packages",
        ".eggs",
        "*.egg-info",
        ".hypothesis",
        "htmlcov",
        "target",       # Rust / Maven
        "vendor",       # Go / PHP
        ".gradle",
        ".idea",
        ".vscode",
        "migrations",   # DB migrations — risky to patch
    }
)

EXCLUDED_EXTENSIONS: frozenset[str] = frozenset(
    {
        # Binary / compiled
        ".pyc", ".pyo", ".pyd", ".so", ".dylib", ".dll", ".exe", ".bin",
        # Archives
        ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".rar",
        # Images / media
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico",
        ".mp4", ".mp3", ".wav", ".avi", ".mov",
        # Documents / fonts
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
        ".ttf", ".otf", ".woff", ".woff2", ".eot",
        # Lock files — never touch
        ".lock",
        # Database files
        ".db", ".sqlite", ".sqlite3",
        # Minified JS/CSS
    }
)

LOCKFILES: frozenset[str] = frozenset(
    {
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "Pipfile.lock",
        "poetry.lock",
        "requirements.lock",
        "Cargo.lock",
        "composer.lock",
        "Gemfile.lock",
        "go.sum",
    }
)

EXCLUDED_FILENAMES: frozenset[str] = frozenset(
    {
        ".DS_Store",
        "Thumbs.db",
        ".gitignore",
        ".gitattributes",
        ".editorconfig",
        ".eslintignore",
        ".prettierignore",
        "CODEOWNERS",
        "LICENSE",
        "LICENCE",
        "CHANGELOG",
        "CHANGELOG.md",
    }
) | LOCKFILES

CONFIG_EXTENSIONS: frozenset[str] = frozenset(
    {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".env", ".conf"}
)

ANALYZABLE_EXTENSIONS: frozenset[str] = frozenset({".py"})  # Python-first

SOURCE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".py", ".js", ".ts", ".jsx", ".tsx",
        ".java", ".go", ".rs", ".rb", ".php",
        ".c", ".cpp", ".h", ".cs",
    }
)


# ──────────────────────────────────────────────────────────────────────────────
# Data Class
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class FileRecord:
    path: str
    relative_path: str
    extension: str
    size_bytes: int
    line_count: int
    is_source: bool
    should_analyze: bool
    skip_reason: Optional[str] = None


# ──────────────────────────────────────────────────────────────────────────────
# Core Functions
# ──────────────────────────────────────────────────────────────────────────────

def is_excluded_dir(dir_name: str) -> bool:
    """Return True if the directory name matches an exclusion pattern."""
    return dir_name in EXCLUDED_DIRS or dir_name.endswith(".egg-info")


def is_binary_file(path: Path) -> bool:
    """Heuristic binary check — read first 8KB and look for null bytes."""
    try:
        chunk = path.read_bytes()[:8192]
        return b"\x00" in chunk
    except OSError:
        return True


def count_lines(path: Path) -> int:
    """Count lines in a text file safely."""
    try:
        return sum(1 for _ in path.read_text(encoding="utf-8", errors="replace").splitlines())
    except Exception:
        return 0


def should_skip_file(path: Path) -> Optional[str]:
    """
    Return a skip reason string if the file should NOT be processed, else None.

    Args:
        path: Absolute path to the file.

    Returns:
        Human-readable skip reason, or None if file is safe to process.
    """
    name = path.name

    if name in EXCLUDED_FILENAMES:
        return f"excluded filename: {name}"

    ext = path.suffix.lower()
    if ext in EXCLUDED_EXTENSIONS:
        return f"excluded extension: {ext}"

    size_kb = path.stat().st_size / 1024
    if size_kb > settings.max_file_size_kb:
        return f"file too large: {size_kb:.0f}KB > {settings.max_file_size_kb}KB"

    if ext not in SOURCE_EXTENSIONS and ext not in CONFIG_EXTENSIONS and ext != ".md":
        return "not a recognized source file"

    if is_binary_file(path):
        return "binary file"

    return None


def build_file_tree(repo_root: str | Path) -> list[FileRecord]:
    """
    Walk the repository and return a filtered list of FileRecord objects.

    Args:
        repo_root: Absolute path to the cloned repository root.

    Returns:
        List of FileRecord objects with analysis eligibility flags.
    """
    repo_root = Path(repo_root)
    records: list[FileRecord] = []
    total = 0

    for dirpath, dirnames, filenames in os.walk(repo_root):
        # Mutate dirnames in-place to prevent os.walk from descending into excluded dirs
        dirnames[:] = [d for d in dirnames if not is_excluded_dir(d)]

        for filename in filenames:
            if total >= settings.max_files_per_repo:
                break

            file_path = Path(dirpath) / filename
            rel_path = str(file_path.relative_to(repo_root)).replace("\\", "/")
            ext = file_path.suffix.lower()

            skip_reason = should_skip_file(file_path)

            is_source = ext in SOURCE_EXTENSIONS
            should_analyze = skip_reason is None and ext in ANALYZABLE_EXTENSIONS

            try:
                size_bytes = file_path.stat().st_size
            except OSError:
                size_bytes = 0

            line_count = count_lines(file_path) if skip_reason is None else 0

            records.append(
                FileRecord(
                    path=str(file_path),
                    relative_path=rel_path,
                    extension=ext,
                    size_bytes=size_bytes,
                    line_count=line_count,
                    is_source=is_source,
                    should_analyze=should_analyze,
                    skip_reason=skip_reason,
                )
            )
            total += 1

    return records
