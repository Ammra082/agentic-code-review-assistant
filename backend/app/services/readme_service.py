"""README assessment and quality scoring service."""
from __future__ import annotations

from pathlib import Path
from typing import Optional


# Sections a strong README should include
STRONG_README_SECTIONS = [
    "installation",
    "usage",
    "getting started",
    "setup",
    "requirements",
    "features",
    "contributing",
    "license",
    "architecture",
    "api",
]

MIN_README_LINES = 30  # READMEs shorter than this are considered weak


def find_readme(repo_root: str | Path) -> Optional[Path]:
    """
    Locate the README file in the repository root.

    Args:
        repo_root: Absolute path to the repository root.

    Returns:
        Path to README file, or None if not found.
    """
    repo_root = Path(repo_root)
    candidates = ["README.md", "README.rst", "README.txt", "README"]
    for name in candidates:
        path = repo_root / name
        if path.exists():
            return path
    return None


def assess_readme_quality(content: str) -> dict:
    """
    Score a README's quality based on content heuristics.

    Args:
        content: README file content.

    Returns:
        Dict with keys: score (0–100), is_weak, missing_sections, line_count.
    """
    if not content or not content.strip():
        return {
            "score": 0,
            "is_weak": True,
            "missing_sections": STRONG_README_SECTIONS,
            "line_count": 0,
        }

    lines = [l for l in content.splitlines() if l.strip()]
    line_count = len(lines)
    lower = content.lower()

    score = 0
    missing = []

    # Line count score (up to 30 points)
    score += min(30, int(line_count / MIN_README_LINES * 30))

    # Section presence (up to 70 points)
    points_per_section = 70 // len(STRONG_README_SECTIONS)
    for section in STRONG_README_SECTIONS:
        if section in lower:
            score += points_per_section
        else:
            missing.append(section)

    is_weak = score < 40 or line_count < MIN_README_LINES

    return {
        "score": min(100, score),
        "is_weak": is_weak,
        "missing_sections": missing,
        "line_count": line_count,
    }


def get_key_files(repo_root: str | Path, file_paths: list[str]) -> list[str]:
    """
    Identify notable files that should inform README content.

    Args:
        repo_root: Absolute path to the repository root.
        file_paths: List of relative file paths in the repo.

    Returns:
        Sorted list of notable filenames.
    """
    notable = []
    important_names = {
        "main.py", "app.py", "server.py", "index.py", "cli.py",
        "setup.py", "pyproject.toml", "requirements.txt",
        "Dockerfile", "docker-compose.yml", "Makefile",
        "package.json", "tsconfig.json",
        ".github/workflows",
    }
    for fp in file_paths:
        name = Path(fp).name
        if name in important_names or any(imp in fp for imp in important_names):
            notable.append(fp)

    return sorted(notable)[:15]
