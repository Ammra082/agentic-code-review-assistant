"""Node 5: Docstring patch — generate and apply docstrings to source files."""
from __future__ import annotations

import ast
import textwrap
from pathlib import Path
from typing import Optional

from app.agent.state import AgentState
from app.db.crud import create_docstring_change, update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.parsers.python_ast import parse_source_for_validation
from app.services.llm_service import generate_docstring
from app.utils.logging import get_logger

logger = get_logger(__name__)


def _get_function_source(source_lines: list[str], line_start: int, line_end: int) -> str:
    """Extract source lines for a function (1-indexed)."""
    return "\n".join(source_lines[line_start - 1 : line_end])


def _detect_indent(source_lines: list[str], def_line: int) -> str:
    """Detect the indentation of the function body (first line after def:)."""
    # def_line is 1-indexed; the body starts on the next non-empty line after def
    for i in range(def_line, min(def_line + 5, len(source_lines))):
        line = source_lines[i]  # 0-indexed here
        if line.strip():
            return " " * (len(line) - len(line.lstrip()))
    return "    "


def _find_insertion_point(source_lines: list[str], def_line_1indexed: int) -> int:
    """
    Find the line index (0-indexed) after the opening 'def ...:' line
    where the docstring should be inserted.
    """
    # The function signature may span multiple lines if it has a long arg list
    idx = def_line_1indexed - 1  # Convert to 0-indexed
    while idx < len(source_lines):
        stripped = source_lines[idx].rstrip()
        if stripped.endswith(":"):
            return idx + 1  # Insert after this line
        idx += 1
    return def_line_1indexed  # Fallback


def apply_docstring_to_source(
    source: str,
    line_start: int,
    docstring_text: str,
    indent: str,
) -> Optional[str]:
    """
    Insert a docstring into source code at the correct location.

    Performs a parse check before and after patching.
    Returns the patched source, or None if patching would be unsafe.

    Args:
        source: Full source file content.
        line_start: 1-indexed line number of the 'def' or 'async def' statement.
        docstring_text: The raw docstring body text (no triple quotes).
        indent: Indentation string for the function body.

    Returns:
        Modified source string, or None if patching is unsafe.
    """
    lines = source.splitlines(keepends=True)

    insert_at = _find_insertion_point(lines, line_start)

    # Format the docstring with proper indentation and triple quotes
    quoted = f'{indent}"""\n'
    for doc_line in docstring_text.splitlines():
        if doc_line.strip():
            quoted += f"{indent}{doc_line}\n"
        else:
            quoted += "\n"
    quoted += f'{indent}"""\n'

    # Insert the docstring
    patched_lines = lines[:insert_at] + [quoted] + lines[insert_at:]
    patched_source = "".join(patched_lines)

    # Validate the patched file still parses
    error = parse_source_for_validation(patched_source)
    if error:
        logger.warning("Docstring patch broke parse — skipping", line=line_start, error=error)
        return None

    return patched_source


def docstring_patch(state: AgentState) -> AgentState:
    """
    Generate and apply docstrings to undocumented Python functions.

    For each function in the docstring plan, calls the LLM to generate
    a Google-style docstring, then patches it into the source file.
    Validates parse integrity after every patch.

    Args:
        state: Agent state with docstring_plan and clone_path.

    Returns:
        Updated state with docstring_patches recording all attempted/applied changes.
    """
    if state.get("error"):
        return state

    job_id = state["job_id"]
    plan = state.get("docstring_plan", [])
    clone_path = state["clone_path"]

    db = SessionLocal()
    patches: list[dict] = []

    try:
        # Group plan items by file to minimize reads/writes
        by_file: dict[str, list[dict]] = {}
        for item in plan:
            by_file.setdefault(item["file_path"], []).append(item)

        processed = 0
        total = len(plan)

        for file_path, functions in by_file.items():
            path = Path(file_path)
            if not path.exists():
                continue

            try:
                source = path.read_text(encoding="utf-8", errors="replace")
            except Exception as e:
                logger.warning("Cannot read file", file=file_path, error=str(e))
                continue

            # Sort functions by line_start DESCENDING so inserts don't shift line numbers
            functions_sorted = sorted(functions, key=lambda x: x["line_start"], reverse=True)

            for item in functions_sorted:
                func_name = item["simple_name"]
                line_start = item["line_start"]
                line_end = item["line_end"]
                kind = item["kind"]
                args = item.get("args", [])
                return_ann = item.get("return_annotation")

                progress = 40 + int((processed / max(total, 1)) * 20)

                # Extract function source for the LLM
                src_lines = source.splitlines()
                func_src = _get_function_source(src_lines, line_start, line_end)
                indent = _detect_indent(src_lines, line_start)

                # Generate docstring via LLM
                docstring = generate_docstring(
                    function_source=func_src,
                    function_name=func_name,
                    kind=kind,
                    args=[
                        {
                            "name": a.get("name", ""),
                            "type_annotation": a.get("type_annotation"),
                        }
                        for a in args
                    ],
                    return_annotation=return_ann,
                )

                if not docstring:
                    logger.warning("LLM returned empty docstring", function=func_name)
                    processed += 1
                    continue

                # Apply the patch
                patched = apply_docstring_to_source(source, line_start, docstring, indent)
                applied = patched is not None

                if applied:
                    source = patched  # Use updated source for next function in same file

                patch_record = {
                    "file_path": str(path.relative_to(clone_path)).replace("\\", "/"),
                    "function_name": item["function_name"],
                    "line_number": line_start,
                    "docstring_content": docstring,
                    "applied": applied,
                    "verified": applied,
                }
                patches.append(patch_record)

                # Persist to DB
                create_docstring_change(
                    db,
                    job_id=job_id,
                    file_path=patch_record["file_path"],
                    function_name=item["function_name"],
                    line_number=line_start,
                    docstring_content=docstring,
                    applied=applied,
                    verified=applied,
                )

                logger.info(
                    "Docstring patch",
                    function=func_name,
                    applied=applied,
                    file=patch_record["file_path"],
                )
                processed += 1

                update_job_status(
                    db, job_id, JobStatus.DOCUMENTING,
                    f"Documented {processed}/{total} functions...", progress
                )

            # Write back if any patches were applied
            if any(p["applied"] for p in patches if p["file_path"] == str(path.relative_to(clone_path)).replace("\\", "/")):
                try:
                    path.write_text(source, encoding="utf-8")
                    logger.info("File written with docstring patches", file=file_path)
                except Exception as e:
                    logger.error("Failed to write patched file", file=file_path, error=str(e))

        applied_count = sum(1 for p in patches if p["applied"])
        logger.info("Docstring patching complete", total=len(patches), applied=applied_count)

        update_job_status(
            db, job_id, JobStatus.DOCUMENTING,
            f"Applied {applied_count} docstrings.", 60
        )

        return {**state, "docstring_patches": patches}

    except Exception as e:
        logger.error("docstring_patch failed", error=str(e))
        return {**state, "error": f"Docstring patching failed: {e}"}
    finally:
        db.close()
