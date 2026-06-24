"""Node 8: README improvement — evaluate and improve weak or missing READMEs."""
from __future__ import annotations

from pathlib import Path

from app.agent.state import AgentState
from app.db.crud import create_readme_change, update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.services.llm_service import generate_readme
from app.services.readme_service import assess_readme_quality, find_readme, get_key_files
from app.utils.logging import get_logger

logger = get_logger(__name__)


def readme_improve(state: AgentState) -> AgentState:
    """
    Evaluate the repository README and generate an improved version if needed.

    If the README is missing or weak (score < 40), generates an improved
    README using the LLM and writes it to the repository root.
    Preserves the original content if it is already comprehensive.

    Args:
        state: Agent state with clone_path, full_name, description, language.

    Returns:
        Updated state with readme_path, readme_original, readme_improved, readme_was_weak.
    """
    if state.get("error"):
        return state

    job_id = state["job_id"]
    clone_path = state["clone_path"]
    full_name = state.get("full_name", "Unknown")
    description = state.get("description", "")
    language = state.get("language", "Python")

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.IMPROVING_README, "Evaluating README...", 72)

        readme_path = find_readme(clone_path)
        original_content = ""

        if readme_path:
            try:
                original_content = readme_path.read_text(encoding="utf-8", errors="replace")
            except Exception:
                original_content = ""
        else:
            # Create a new README.md at root
            readme_path = Path(clone_path) / "README.md"

        quality = assess_readme_quality(original_content)
        logger.info("README quality assessed", score=quality["score"], weak=quality["is_weak"])

        if not quality["is_weak"]:
            logger.info("README is already sufficient — skipping improvement")
            update_job_status(
                db, job_id, JobStatus.IMPROVING_README,
                "README is already comprehensive — no changes needed.", 75
            )
            return {
                **state,
                "readme_path": str(readme_path),
                "readme_original": original_content,
                "readme_improved": None,
                "readme_was_weak": False,
            }

        # Collect key files for context
        file_paths = [rec["relative_path"] for rec in state.get("file_records", [])]
        key_files = get_key_files(clone_path, file_paths)

        update_job_status(
            db, job_id, JobStatus.IMPROVING_README, "Generating improved README...", 73
        )

        improved = generate_readme(
            full_name=full_name,
            description=description,
            language=language,
            key_files=key_files,
            existing_readme=original_content,
        )

        if not improved:
            logger.warning("README generation returned empty — skipping")
            return {
                **state,
                "readme_path": str(readme_path),
                "readme_original": original_content,
                "readme_improved": None,
                "readme_was_weak": True,
            }

        # Write improved README to clone
        try:
            readme_path.write_text(improved, encoding="utf-8")
            logger.info("README written", path=str(readme_path))
        except Exception as e:
            logger.error("Failed to write README", error=str(e))
            return {
                **state,
                "readme_path": str(readme_path),
                "readme_original": original_content,
                "readme_improved": None,
                "readme_was_weak": True,
            }

        # Persist to DB
        create_readme_change(
            db,
            job_id=job_id,
            original_content=original_content,
            improved_content=improved,
            reason=f"README score was {quality['score']}/100 (weak)",
            applied=True,
        )

        update_job_status(
            db, job_id, JobStatus.IMPROVING_README,
            "README improved successfully.", 75
        )

        return {
            **state,
            "readme_path": str(readme_path),
            "readme_original": original_content,
            "readme_improved": improved,
            "readme_was_weak": True,
        }

    except Exception as e:
        logger.error("readme_improve failed", error=str(e))
        # Don't hard-fail on README errors
        return {
            **state,
            "readme_original": "",
            "readme_improved": None,
            "readme_was_weak": False,
            "error": None,
        }
    finally:
        db.close()
