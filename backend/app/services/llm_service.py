"""LLM service — Groq client wrappers for docstring generation and bug explanation."""
from __future__ import annotations

import json
from typing import Any, Optional

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

from app.utils.config import settings
from app.utils.logging import get_logger
from app.utils.text import make_google_docstring

logger = get_logger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# LLM Client
# ──────────────────────────────────────────────────────────────────────────────

def get_llm(temperature: float = 0.1) -> ChatGroq:
    """Return a ChatGroq client configured for the default model."""
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=temperature,
        max_tokens=2048,
    )


# ──────────────────────────────────────────────────────────────────────────────
# Docstring Generation
# ──────────────────────────────────────────────────────────────────────────────

DOCSTRING_SYSTEM = """You are an expert Python technical writer. Your task is to write a concise, accurate Google-style docstring for a Python function based on its source code.

Rules:
- Write only what is actually evident from the code. Do NOT invent behavior.
- Keep the one-line summary on the first line.
- Include Args only if the function has non-trivial parameters (skip self/cls).
- Include Returns only if the function actually returns a value.
- Include Raises only if the function explicitly raises exceptions.
- Use proper Python type names in annotations (str, int, list, dict, Optional[X], etc.).
- Be concise. 1–3 sentences max per section item.
- Do NOT wrap in triple quotes — just return the raw docstring content.
- Output ONLY the docstring text, nothing else."""

DOCSTRING_USER_TEMPLATE = """Write a Google-style docstring for this Python function:

```python
{source}
```

Function name: {name}
Kind: {kind}
Arguments: {args}
Return annotation: {return_annotation}

Return ONLY the raw docstring text (no triple quotes, no markdown fences)."""


def generate_docstring(
    function_source: str,
    function_name: str,
    kind: str,
    args: list[dict],
    return_annotation: Optional[str],
) -> Optional[str]:
    """
    Generate a Google-style docstring for a Python function via the LLM.

    Args:
        function_source: Raw source code of the function.
        function_name: Name of the function.
        kind: One of 'function', 'method', 'async_function', 'async_method'.
        args: List of arg dicts with keys 'name', 'type_annotation', 'default'.
        return_annotation: Return type annotation string, or None.

    Returns:
        Generated docstring text, or None if generation failed.
    """
    llm = get_llm(temperature=0.1)

    args_str = ", ".join(
        f"{a['name']}: {a.get('type_annotation', 'unknown')}" for a in args
    ) if args else "none"

    prompt = DOCSTRING_USER_TEMPLATE.format(
        source=function_source[:2000],  # Truncate very long functions
        name=function_name,
        kind=kind,
        args=args_str,
        return_annotation=return_annotation or "not annotated",
    )

    try:
        response = llm.invoke([
            SystemMessage(content=DOCSTRING_SYSTEM),
            HumanMessage(content=prompt),
        ])
        text = response.content.strip()
        # Remove accidental triple-quote wrapping
        if text.startswith('"""') or text.startswith("'''"):
            text = text.strip('"`\'')
        return text if text else None
    except Exception as e:
        logger.warning("Docstring generation failed", function=function_name, error=str(e))
        return None


# ──────────────────────────────────────────────────────────────────────────────
# Bug Explanation
# ──────────────────────────────────────────────────────────────────────────────

BUG_EXPLAIN_SYSTEM = """You are a senior code reviewer explaining code issues to a developer.
Given a rule-detected code issue, provide:
1. A plain-English explanation of why this is problematic.
2. A concrete, minimal fix suggestion.

Be specific, accurate, and direct. Do NOT be speculative. Only explain what the rule actually found.
Respond with valid JSON with keys: "explanation" and "suggested_fix"."""

BUG_EXPLAIN_TEMPLATE = """Rule triggered: {rule_name}
File: {file_path}
Line {line_start}: {code_snippet}

Explain the issue and suggest a fix. Respond with JSON only."""


def explain_bug_finding(
    rule_name: str,
    file_path: str,
    line_start: int,
    code_snippet: str,
) -> tuple[str, str]:
    """
    Use the LLM to explain a rule-detected bug finding.

    Args:
        rule_name: The rule that was triggered.
        file_path: Relative path to the file.
        line_start: Line number where the issue was found.
        code_snippet: The offending code snippet (1–5 lines).

    Returns:
        Tuple of (explanation, suggested_fix). Falls back to defaults on error.
    """
    llm = get_llm(temperature=0.0)
    prompt = BUG_EXPLAIN_TEMPLATE.format(
        rule_name=rule_name,
        file_path=file_path,
        line_start=line_start,
        code_snippet=code_snippet[:500],
    )

    try:
        response = llm.invoke([
            SystemMessage(content=BUG_EXPLAIN_SYSTEM),
            HumanMessage(content=prompt),
        ])
        text = response.content.strip()
        # Strip markdown code fences if present
        if "```" in text:
            text = text.split("```")[1].strip()
            if text.startswith("json"):
                text = text[4:].strip()
        data = json.loads(text)
        return data.get("explanation", ""), data.get("suggested_fix", "")
    except Exception as e:
        logger.warning("Bug explanation failed", rule=rule_name, error=str(e))
        return f"This code pattern ({rule_name}) may indicate a code quality issue.", "Review and address according to best practices."


# ──────────────────────────────────────────────────────────────────────────────
# README Generation
# ──────────────────────────────────────────────────────────────────────────────

README_SYSTEM = """You are a technical writer creating a high-quality README.md for a software project.

Rules:
- Use proper Markdown formatting with headers, code blocks, and lists.
- Be accurate — only describe what is actually visible in the codebase.
- Do NOT make up features that aren't present.
- Include: project overview, how to run it, architecture summary, key features, assumptions/limitations.
- Keep it professional and developer-focused.
- Output ONLY the Markdown content."""

README_TEMPLATE = """Create an improved README.md for this repository.

Repository: {full_name}
Description: {description}
Primary language: {language}
Key files detected: {key_files}
Existing README content (may be weak or missing):
---
{existing_readme}
---

Write a comprehensive, accurate README.md in Markdown. Do NOT wrap in code fences."""


def generate_readme(
    full_name: str,
    description: str,
    language: str,
    key_files: list[str],
    existing_readme: str,
) -> Optional[str]:
    """
    Generate an improved README.md using the LLM.

    Args:
        full_name: Repository full name (owner/repo).
        description: Repository description from GitHub.
        language: Primary programming language.
        key_files: Notable files found in the repo.
        existing_readme: Current README content (may be empty or weak).

    Returns:
        Improved README Markdown string, or None on failure.
    """
    llm = get_llm(temperature=0.2)

    prompt = README_TEMPLATE.format(
        full_name=full_name,
        description=description or "Not provided",
        language=language or "Unknown",
        key_files=", ".join(key_files[:20]),
        existing_readme=existing_readme[:3000] if existing_readme else "(none)",
    )

    try:
        response = llm.invoke([
            SystemMessage(content=README_SYSTEM),
            HumanMessage(content=prompt),
        ])
        return response.content.strip()
    except Exception as e:
        logger.warning("README generation failed", error=str(e))
        return None
