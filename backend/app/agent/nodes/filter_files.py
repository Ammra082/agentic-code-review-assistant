"""Node 2: Filter files — walk the repo and build a filtered file tree."""
from __future__ import annotations

from dataclasses import asdict

from app.agent.state import AgentState
from app.db.crud import create_file_meta, update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.parsers.file_filters import build_file_tree
from app.utils.logging import get_logger

logger = get_logger(__name__)


def filter_files(state: AgentState) -> AgentState:
    """
    Walk the cloned repository and classify files for analysis.

    Builds a filtered file tree, stores file metadata in the database,
    and populates the list of Python files eligible for AST analysis.

    Args:
        state: Current agent state with clone_path set.

    Returns:
        Updated state with file_records and analyzable_files populated.
    """
    if state.get("error"):
        return state

    job_id = state["job_id"]
    clone_path = state["clone_path"]

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.ANALYZING, "Scanning file tree...", 22)

        records = build_file_tree(clone_path)
        logger.info("File tree built", total=len(records))

        file_dicts = []
        analyzable = []

        for rec in records:
            d = asdict(rec)
            file_dicts.append(d)

            # Persist file metadata
            create_file_meta(
                db,
                job_id,
                path=rec.path,
                extension=rec.extension,
                size_bytes=rec.size_bytes,
                line_count=rec.line_count,
                is_source=rec.is_source,
                should_analyze=rec.should_analyze,
            )

            if rec.should_analyze:
                analyzable.append(rec.path)

        logger.info(
            "Files classified",
            total=len(records),
            analyzable=len(analyzable),
        )

        update_job_status(
            db, job_id, JobStatus.ANALYZING,
            f"Found {len(analyzable)} Python files to analyze.", 25
        )

        return {
            **state,
            "file_records": file_dicts,
            "analyzable_files": analyzable,
        }

    except Exception as e:
        logger.error("filter_files failed", error=str(e))
        return {**state, "error": f"File filtering failed: {e}"}
    finally:
        db.close()
