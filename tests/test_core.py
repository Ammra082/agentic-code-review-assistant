"""
Basic smoke tests for core utilities.
Run from project root: pytest tests/ -v
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


def test_github_url_parsing():
    from app.utils.text import extract_github_owner_repo
    
    cases = [
        ("https://github.com/pallets/flask", ("pallets", "flask")),
        ("https://github.com/pallets/flask.git", ("pallets", "flask")),
        ("https://github.com/tiangolo/fastapi/", ("tiangolo", "fastapi")),
        ("git@github.com:encode/httpx.git", ("encode", "httpx")),
        ("not-a-url", None),
        ("https://gitlab.com/owner/repo", None),
    ]
    
    for url, expected in cases:
        result = extract_github_owner_repo(url)
        assert result == expected, f"URL {url!r}: expected {expected}, got {result}"


def test_readme_quality_scoring():
    from app.services.readme_service import assess_readme_quality
    
    # Weak README
    weak = "# My Project\nA thing."
    result = assess_readme_quality(weak)
    assert result["is_weak"] is True
    assert result["score"] < 40
    
    # Missing README
    empty = ""
    result = assess_readme_quality(empty)
    assert result["score"] == 0
    assert result["is_weak"] is True
    
    # Strong README
    strong = """
# My Project

## Installation
pip install myproject

## Usage
```python
import myproject
myproject.run()
```

## Features
- Feature 1
- Feature 2

## Contributing
Fork and submit a PR.

## License
MIT

## Architecture
The project is structured as a FastAPI backend with a React frontend.

## Getting Started
Run `docker-compose up` to start all services.

## Requirements
- Python 3.11+
- Node.js 20+
""" * 2
    result = assess_readme_quality(strong)
    assert result["is_weak"] is False


def test_file_filters():
    from app.parsers.file_filters import is_excluded_dir, EXCLUDED_DIRS
    
    for excluded in ["node_modules", "venv", ".git", "__pycache__", ".next"]:
        assert is_excluded_dir(excluded), f"{excluded} should be excluded"
    
    assert not is_excluded_dir("src")
    assert not is_excluded_dir("backend")
    assert not is_excluded_dir("tests")


def test_python_ast_parse_error():
    from app.parsers.python_ast import parse_source_for_validation
    
    # Valid code
    result = parse_source_for_validation("def foo(): pass")
    assert result is None
    
    # Invalid code
    result = parse_source_for_validation("def foo(: pass")
    assert result is not None
    assert "SyntaxError" in result


def test_bug_scanner_bare_except():
    import ast
    from app.agent.nodes.bug_scan_rules import BugScanner
    
    source = """
def foo():
    try:
        x = 1
    except:
        pass
"""
    tree = ast.parse(source)
    lines = source.splitlines()
    scanner = BugScanner(lines, "test.py")
    scanner.visit(tree)
    
    rules = [f.rule_name for f in scanner.findings]
    assert "bare_except" in rules


def test_bug_scanner_mutable_default():
    import ast
    from app.agent.nodes.bug_scan_rules import BugScanner
    
    source = """
def append(items=[]):
    items.append(1)
    return items
"""
    tree = ast.parse(source)
    lines = source.splitlines()
    scanner = BugScanner(lines, "test.py")
    scanner.visit(tree)
    
    rules = [f.rule_name for f in scanner.findings]
    assert "mutable_default_argument" in rules
