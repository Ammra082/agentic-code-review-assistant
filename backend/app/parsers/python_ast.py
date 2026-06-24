"""
Python AST parser — extracts functions, methods, classes, and docstring presence.
All analysis is purely structural; no execution of user code.
"""
from __future__ import annotations

import ast
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class ArgInfo:
    name: str
    type_annotation: Optional[str] = None
    default: Optional[str] = None


@dataclass
class FunctionInfo:
    name: str
    qualified_name: str
    kind: str  # "function" | "method" | "async_function" | "async_method"
    line_start: int
    line_end: int
    has_docstring: bool
    signature: str
    args: list[ArgInfo] = field(default_factory=list)
    decorators: list[str] = field(default_factory=list)
    return_annotation: Optional[str] = None
    body_lines: int = 0
    class_name: Optional[str] = None


@dataclass
class ClassInfo:
    name: str
    line_start: int
    line_end: int
    has_docstring: bool
    methods: list[FunctionInfo] = field(default_factory=list)
    bases: list[str] = field(default_factory=list)


@dataclass
class FileAnalysis:
    path: str
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)
    parse_error: Optional[str] = None

    @property
    def all_functions(self) -> list[FunctionInfo]:
        """Return both top-level functions and all class methods."""
        all_f: list[FunctionInfo] = list(self.functions)
        for cls in self.classes:
            all_f.extend(cls.methods)
        return all_f

    @property
    def undocumented(self) -> list[FunctionInfo]:
        return [f for f in self.all_functions if not f.has_docstring]

    @property
    def total_count(self) -> int:
        return len(self.all_functions)

    @property
    def documented_count(self) -> int:
        return sum(1 for f in self.all_functions if f.has_docstring)


def _annotation_to_str(node: ast.expr | None) -> Optional[str]:
    """Convert an AST annotation node to a human-readable string."""
    if node is None:
        return None
    try:
        return ast.unparse(node)
    except Exception:
        return None


def _default_to_str(node: ast.expr | None) -> Optional[str]:
    """Safely render a default value node."""
    if node is None:
        return None
    try:
        return ast.unparse(node)
    except Exception:
        return "..."


def _extract_args(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[ArgInfo]:
    """Extract argument names, type annotations, and defaults from a function node."""
    args_obj = func_node.args
    all_args = args_obj.posonlyargs + args_obj.args

    # Align defaults (they are right-aligned)
    n_args = len(all_args)
    n_defaults = len(args_obj.defaults)
    pad = n_args - n_defaults
    defaults = [None] * pad + list(args_obj.defaults)

    result: list[ArgInfo] = []
    for arg, default in zip(all_args, defaults):
        if arg.arg == "self" or arg.arg == "cls":
            continue
        result.append(
            ArgInfo(
                name=arg.arg,
                type_annotation=_annotation_to_str(arg.annotation),
                default=_default_to_str(default),
            )
        )

    # *args
    if args_obj.vararg:
        result.append(ArgInfo(name=f"*{args_obj.vararg.arg}"))

    # **kwargs
    if args_obj.kwarg:
        result.append(ArgInfo(name=f"**{args_obj.kwarg.arg}"))

    return result


def _build_signature(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Reconstruct a minimal function signature string."""
    try:
        return ast.unparse(func_node).split(":\n")[0].strip()
    except Exception:
        return f"def {func_node.name}(...)"


def _has_docstring(node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef) -> bool:
    """Return True if the first statement in the body is a string literal."""
    if not node.body:
        return False
    first = node.body[0]
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
        return isinstance(first.value.value, str)
    return False


def _extract_decorators(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    result = []
    for dec in func_node.decorator_list:
        try:
            result.append(ast.unparse(dec))
        except Exception:
            result.append("<decorator>")
    return result


def _extract_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    class_name: Optional[str] = None,
) -> FunctionInfo:
    """Build a FunctionInfo from an AST function/async-function node."""
    is_async = isinstance(node, ast.AsyncFunctionDef)
    in_class = class_name is not None
    kind_map = {
        (False, False): "function",
        (True, False): "async_function",
        (False, True): "method",
        (True, True): "async_method",
    }
    kind = kind_map[(is_async, in_class)]

    qualified = f"{class_name}.{node.name}" if class_name else node.name
    args = _extract_args(node)
    body_lines = (node.end_lineno or node.lineno) - node.lineno

    return FunctionInfo(
        name=node.name,
        qualified_name=qualified,
        kind=kind,
        line_start=node.lineno,
        line_end=node.end_lineno or node.lineno,
        has_docstring=_has_docstring(node),
        signature=_build_signature(node),
        args=args,
        decorators=_extract_decorators(node),
        return_annotation=_annotation_to_str(node.returns),
        body_lines=body_lines,
        class_name=class_name,
    )


def analyze_python_file(path: str | Path) -> FileAnalysis:
    """
    Parse a Python source file and extract all functions, methods, and classes.

    Args:
        path: Absolute path to the Python source file.

    Returns:
        FileAnalysis containing structured function and class data.
        If parsing fails, parse_error is set and lists are empty.
    """
    path = Path(path)
    analysis = FileAnalysis(path=str(path))

    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as e:
        analysis.parse_error = f"SyntaxError: {e}"
        return analysis
    except Exception as e:
        analysis.parse_error = str(e)
        return analysis

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            cls_info = ClassInfo(
                name=node.name,
                line_start=node.lineno,
                line_end=node.end_lineno or node.lineno,
                has_docstring=_has_docstring(node),
                bases=[_annotation_to_str(b) or "" for b in node.bases],
            )
            # Extract methods
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    cls_info.methods.append(_extract_function(item, class_name=node.name))
            analysis.classes.append(cls_info)

    # Top-level functions only
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            analysis.functions.append(_extract_function(node))

    return analysis


def parse_source_for_validation(source: str) -> Optional[str]:
    """
    Attempt to parse Python source code.

    Args:
        source: Python source code string.

    Returns:
        Error message string if parsing fails, None if parsing succeeds.
    """
    try:
        ast.parse(source)
        return None
    except SyntaxError as e:
        return f"SyntaxError at line {e.lineno}: {e.msg}"
    except Exception as e:
        return str(e)
