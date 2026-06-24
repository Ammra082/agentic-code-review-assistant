"""
LangGraph agent pipeline — wires all 12 nodes into a sequential graph
with error-gate edges at each step.
"""
from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.agent.state import AgentState
from app.agent.nodes.ingest_repo import ingest_repo
from app.agent.nodes.filter_files import filter_files
from app.agent.nodes.ast_analysis import ast_analysis
from app.agent.nodes.docstring_plan import docstring_plan
from app.agent.nodes.docstring_patch import docstring_patch
from app.agent.nodes.bug_scan_rules import bug_scan_rules
from app.agent.nodes.bug_explain_llm import bug_explain_llm
from app.agent.nodes.readme_improve import readme_improve
from app.agent.nodes.verify_changes import verify_changes
from app.agent.nodes.git_commit_push import git_commit_push
from app.agent.nodes.create_pr import create_pr
from app.agent.nodes.assemble_report import assemble_report
from app.utils.logging import get_logger

logger = get_logger(__name__)


def _should_continue(state: AgentState) -> str:
    """
    Routing function — if an unrecoverable error is set, route to assemble_report
    so the job is marked complete (failed) rather than hanging.
    """
    if state.get("error") and _is_fatal(state["error"]):
        return "assemble_report"
    return "continue"


def _is_fatal(error: str) -> bool:
    """Return True if the error string represents a hard failure that blocks all further work."""
    fatal_keywords = [
        "Repository ingestion failed",
        "File filtering failed",
        "AST analysis failed",
        "Git push failed",
    ]
    return any(kw in error for kw in fatal_keywords)


def build_graph() -> StateGraph:
    """
    Build and compile the LangGraph review pipeline.

    The pipeline is:
    ingest_repo → filter_files → ast_analysis → docstring_plan →
    docstring_patch → bug_scan_rules → bug_explain_llm →
    readme_improve → verify_changes → git_commit_push →
    create_pr → assemble_report → END

    Returns:
        Compiled StateGraph ready to invoke.
    """
    workflow = StateGraph(AgentState)

    # Register all nodes
    workflow.add_node("ingest_repo", ingest_repo)
    workflow.add_node("filter_files", filter_files)
    workflow.add_node("ast_analysis", ast_analysis)
    workflow.add_node("docstring_plan", docstring_plan)
    workflow.add_node("docstring_patch", docstring_patch)
    workflow.add_node("bug_scan_rules", bug_scan_rules)
    workflow.add_node("bug_explain_llm", bug_explain_llm)
    workflow.add_node("readme_improve", readme_improve)
    workflow.add_node("verify_changes", verify_changes)
    workflow.add_node("git_commit_push", git_commit_push)
    workflow.add_node("create_pr", create_pr)
    workflow.add_node("assemble_report", assemble_report)

    # Entry point
    workflow.set_entry_point("ingest_repo")

    # Sequential edges with error-gate routing after critical nodes
    workflow.add_conditional_edges(
        "ingest_repo",
        _should_continue,
        {"continue": "filter_files", "assemble_report": "assemble_report"},
    )
    workflow.add_conditional_edges(
        "filter_files",
        _should_continue,
        {"continue": "ast_analysis", "assemble_report": "assemble_report"},
    )
    workflow.add_conditional_edges(
        "ast_analysis",
        _should_continue,
        {"continue": "docstring_plan", "assemble_report": "assemble_report"},
    )

    # Non-critical nodes: errors are tolerated, pipeline continues
    workflow.add_edge("docstring_plan", "docstring_patch")
    workflow.add_edge("docstring_patch", "bug_scan_rules")
    workflow.add_edge("bug_scan_rules", "bug_explain_llm")
    workflow.add_edge("bug_explain_llm", "readme_improve")
    workflow.add_edge("readme_improve", "verify_changes")

    workflow.add_conditional_edges(
        "verify_changes",
        _should_continue,
        {"continue": "git_commit_push", "assemble_report": "assemble_report"},
    )
    workflow.add_conditional_edges(
        "git_commit_push",
        _should_continue,
        {"continue": "create_pr", "assemble_report": "assemble_report"},
    )

    workflow.add_edge("create_pr", "assemble_report")
    workflow.add_edge("assemble_report", END)

    return workflow.compile()


# Module-level compiled graph instance
review_graph = build_graph()
