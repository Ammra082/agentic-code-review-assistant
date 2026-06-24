"""Node 3: AST analysis — parse Python files and extract function inventory."""
from __future__ import annotations

from dataclasses import asdict

from app.agent.state import AgentState
from app.db.crud import create_file_meta, create_function, get_file_metas, update_file_meta, update_job_status
from app.db.models import JobStatus
from app.db.session import SessionLocal
from app.parsers.python_ast import analyze_python_file
from app.utils.logging import get_logger

logger = get_logger(__name__)


def ast_analysis(state: AgentState) -> AgentState:
    """
    Parse all analyzable Python files using the AST and extract function inventory.

    Args:
        state: Current agent state with analyzable_files populated.

    Returns:
        Updated state with function_inventory containing all discovered functions/methods.
    """
    if state.get("error"):
        return state

    job_id = state["job_id"]
    analyzable = state.get("analyzable_files", [])

    db = SessionLocal()
    try:
        update_job_status(db, job_id, JobStatus.ANALYZING, "Running AST analysis...", 28)

        all_functions: list[dict] = []
        file_metas = {fm.path: fm for fm in get_file_metas(db, job_id)}

        parse_errors = 0
        for idx, file_path in enumerate(analyzable):
            analysis = analyze_python_file(file_path)

            if analysis.parse_error:
                logger.warning("AST parse error", file=file_path, error=analysis.parse_error)
                parse_errors += 1
                continue

            # Update file metadata with function counts
            fm = file_metas.get(file_path)
            if fm:
                update_file_meta(
                    db,
                    fm.id,
                    function_count=analysis.total_count,
                    documented_count=analysis.documented_count,
                )

            # Store each function in DB and collect for state
            for func in analysis.all_functions:
                func_dict = asdict(func)
                func_dict["file_path"] = file_path

                if fm:
                    create_function(
                        db,
                        file_meta_id=fm.id,
                        job_id=job_id,
                        name=func.name,
                        qualified_name=func.qualified_name,
                        kind=func.kind,
                        line_start=func.line_start,
                        line_end=func.line_end,
                        has_docstring=func.has_docstring,
                        signature=func.signature,
                        decorators=func.decorators,
                        return_annotation=func.return_annotation,
                        args_json=[asdict(a) for a in func.args],
                    )

                all_functions.append(func_dict)

        total_funcs = len(all_functions)
        undoc = sum(1 for f in all_functions if not f["has_docstring"])

        logger.info(
            "AST analysis complete",
            files=len(analyzable),
            functions=total_funcs,
            undocumented=undoc,
            parse_errors=parse_errors,
        )

        update_job_status(
            db, job_id, JobStatus.ANALYZING,
            f"Found {total_funcs} functions ({undoc} undocumented) in {len(analyzable)} files.", 35
        )

        return {
            **state,
            "function_inventory": all_functions,
        }

    except Exception as e:
        logger.error("ast_analysis failed", error=str(e))
        return {**state, "error": f"AST analysis failed: {e}"}
    finally:
        db.close()
