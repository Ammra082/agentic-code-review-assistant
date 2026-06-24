"""Node 4: Docstring plan — select undocumented functions for LLM generation."""
from __future__ import annotations

from pathlib import Path

from app.agent.state import AgentState
from app.db.crud import update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.utils.config import settings
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Skip trivially short functions — usually not worth documenting
MIN_BODY_LINES = 2

# Private helper names to skip
SKIP_NAME_PREFIXES = ("__", "_test_", "test_")


def docstring_plan(state: AgentState) -> AgentState:
    """
    Select undocumented functions and prepare the docstring generation plan.

    Applies conservative selection criteria: skips private/dunder methods,
    trivially short functions, and respects the global function limit.

    Args:
        state: Current agent state with function_inventory populated.

    Returns:
        Updated state with docstring_plan list of functions to document.
    """
    if state.get("error"):
        return state

    job_id = state["job_id"]
    inventory = state.get("function_inventory", [])

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.DOCUMENTING, "Planning docstring generation...", 37)

        plan: list[dict] = []

        for func in inventory:
            if func.get("has_docstring"):
                continue

            name = func.get("name", "")
            body_lines = func.get("body_lines", 0)

            # Skip dunder methods (except __init__ and __call__)
            if name.startswith("__") and name.endswith("__"):
                if name not in ("__init__", "__call__", "__new__"):
                    continue

            # Skip test functions
            if name.startswith("test_") or name.startswith("_test_"):
                continue

            # Skip trivially short functions
            if body_lines < MIN_BODY_LINES:
                continue

            plan.append({
                "file_path": func["file_path"],
                "function_name": func["qualified_name"],
                "simple_name": func["name"],
                "kind": func["kind"],
                "line_start": func["line_start"],
                "line_end": func["line_end"],
                "args": func.get("args_json") or func.get("args", []),
                "return_annotation": func.get("return_annotation"),
                "class_name": func.get("class_name"),
            })

            if len(plan) >= settings.max_functions_per_job:
                logger.warning(
                    "Docstring plan capped at limit",
                    limit=settings.max_functions_per_job
                )
                break

        logger.info("Docstring plan ready", count=len(plan))
        update_job_status(
            db, job_id, JobStatus.DOCUMENTING,
            f"Generating docstrings for {len(plan)} functions...", 40
        )

        return {**state, "docstring_plan": plan}

    except Exception as e:
        logger.error("docstring_plan failed", error=str(e))
        return {**state, "error": f"Docstring planning failed: {e}"}
    finally:
        db.close()
