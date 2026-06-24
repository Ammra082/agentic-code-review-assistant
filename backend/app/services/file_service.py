"""File service — utility functions for reading and writing source files safely."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.utils.logging import get_logger

logger = get_logger(__name__)


def safe_read(path: str | Path, encoding: str = "utf-8") -> Optional[str]:
    """
    Safely read a text file.

    Args:
        path: Absolute path to the file.
        encoding: File encoding (default utf-8).

    Returns:
        File content as string, or None if reading fails.
    """
    try:
        return Path(path).read_text(encoding=encoding, errors="replace")
    except Exception as e:
        logger.warning("Failed to read file", path=str(path), error=str(e))
        return None


def safe_write(path: str | Path, content: str, encoding: str = "utf-8") -> bool:
    """
    Safely write content to a file.

    Args:
        path: Absolute path to the target file.
        content: Content to write.
        encoding: File encoding (default utf-8).

    Returns:
        True if write succeeded, False otherwise.
    """
    try:
        Path(path).write_text(content, encoding=encoding)
        return True
    except Exception as e:
        logger.error("Failed to write file", path=str(path), error=str(e))
        return False
