"""Text manipulation utilities shared across the application."""
from __future__ import annotations

import re
import textwrap
from typing import Optional


def dedent_and_strip(text: str) -> str:
    """Remove common leading whitespace and strip surrounding blank lines."""
    return textwrap.dedent(text).strip()


def truncate(text: str, max_chars: int = 500, suffix: str = "…") -> str:
    """Truncate *text* to *max_chars*, appending *suffix* if truncated."""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - len(suffix)] + suffix


def extract_github_owner_repo(url: str) -> tuple[str, str] | None:
    """
    Parse a GitHub URL and return (owner, repo) or None if not matched.

    Supports HTTPS and SSH variants:
    - https://github.com/owner/repo
    - https://github.com/owner/repo.git
    - git@github.com:owner/repo.git
    """
    url = url.strip().rstrip("/")

    patterns = [
        r"https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?$",
        r"git@github\.com:([^/]+)/([^/]+?)(?:\.git)?$",
    ]
    for pattern in patterns:
        m = re.match(pattern, url)
        if m:
            return m.group(1), m.group(2)
    return None


def indent_block(text: str, spaces: int) -> str:
    """Indent every line of *text* by *spaces* spaces."""
    prefix = " " * spaces
    return "\n".join(prefix + line if line.strip() else line for line in text.splitlines())


def make_google_docstring(
    summary: str,
    args: list[dict] | None = None,
    returns: Optional[str] = None,
    raises: list[dict] | None = None,
    indent: int = 4,
) -> str:
    """
    Assemble a Google-style docstring string (without surrounding triple quotes).

    Args:
        summary: One-line summary sentence.
        args: List of dicts with keys 'name', 'type', 'description'.
        returns: String describing the return value, or None.
        raises: List of dicts with keys 'exc', 'description'.
        indent: Number of spaces for inner indentation.

    Returns:
        The formatted docstring body (without triple-quote delimiters).
    """
    pad = " " * indent
    lines: list[str] = [summary]

    if args:
        lines.append("")
        lines.append(f"{pad}Args:")
        for arg in args:
            type_hint = f" ({arg['type']})" if arg.get("type") else ""
            lines.append(f"{pad}    {arg['name']}{type_hint}: {arg['description']}")

    if returns:
        lines.append("")
        lines.append(f"{pad}Returns:")
        lines.append(f"{pad}    {returns}")

    if raises:
        lines.append("")
        lines.append(f"{pad}Raises:")
        for exc in raises:
            lines.append(f"{pad}    {exc['exc']}: {exc['description']}")

    return "\n".join(lines)


def slugify_repo_url(url: str) -> str:
    """Create a filesystem-safe slug from a GitHub URL."""
    url = url.strip().rstrip("/").rstrip(".git")
    # Keep only alphanumerics, hyphens, underscores, and dots
    slug = re.sub(r"[^\w\-.]", "_", url.split("github.com/")[-1])
    return slug[:80]


def count_lines(text: str) -> int:
    """Count non-empty lines in *text*."""
    return sum(1 for line in text.splitlines() if line.strip())


def is_likely_secret(value: str) -> bool:
    """
    Heuristic check: does *value* look like a hardcoded secret or token?

    Returns True for long alphanumeric strings that resemble API keys,
    JWTs, or bearer tokens.
    """
    if len(value) < 20:
        return False
    # High entropy alphanumeric strings (no spaces, mixed case + digits)
    if re.match(r'^[A-Za-z0-9_\-]{20,}$', value):
        has_upper = any(c.isupper() for c in value)
        has_lower = any(c.islower() for c in value)
        has_digit = any(c.isdigit() for c in value)
        if has_upper and has_lower and has_digit:
            return True
    return False
