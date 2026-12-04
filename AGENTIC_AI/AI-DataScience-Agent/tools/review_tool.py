"""Static checks for generated Python and notebook code; never executes reviewed code."""

import ast
from pathlib import Path
from typing import Any

import nbformat

BLOCKED_CALLS = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "system",
    "popen",
    "remove",
    "unlink",
    "rmdir",
    "rmtree",
    "run",
    "Popen",
}
BLOCKED_IMPORTS = {"subprocess", "socket", "shutil"}


def _review_source(source: str) -> dict[str, Any]:
    errors = []
    warnings = []
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return {
            "passed": False,
            "errors": [f"Syntax error on line {error.lineno}: {error.msg}"],
            "warnings": [],
        }

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            modules = (
                [alias.name.split(".")[0] for alias in node.names]
                if isinstance(node, ast.Import)
                else [(node.module or "").split(".")[0]]
            )
            for module in modules:
                if module in BLOCKED_IMPORTS:
                    errors.append(f"Import requires manual review: {module}")
        if isinstance(node, ast.Call):
            name = node.func.id if isinstance(node.func, ast.Name) else (
                node.func.attr if isinstance(node.func, ast.Attribute) else ""
            )
            if name in BLOCKED_CALLS:
                errors.append(f"Potentially unsafe call requires manual review: {name}")

    if "Path(" in source and ".resolve()" not in source:
        warnings.append("Review all file paths and confirm they stay inside the project.")
    if not errors:
        warnings.append(
            "Static checks cannot prove code is safe. Inspect the complete source before approval."
        )
    return {"passed": not errors, "errors": errors, "warnings": warnings}


def review_script(script_path: str | Path) -> dict[str, Any]:
    """Parse a Python script and report syntax and basic unsafe-operation findings."""
    path = Path(script_path)
    return _review_source(path.read_text(encoding="utf-8"))


def review_notebook(notebook_path: str | Path) -> dict[str, Any]:
    """Review every code cell in a notebook without executing it."""
    path = Path(notebook_path)
    try:
        notebook = nbformat.read(path, as_version=4)
    except (OSError, nbformat.ValidationError, ValueError) as error:
        return {"passed": False, "errors": [str(error)], "warnings": []}

    reviews = [
        _review_source(cell.source)
        for cell in notebook.cells
        if cell.cell_type == "code"
    ]
    errors = [error for result in reviews for error in result["errors"]]
    warnings = [warning for result in reviews for warning in result["warnings"]]
    if not reviews:
        errors.append("Notebook contains no code cells.")
    return {"passed": not errors, "errors": errors, "warnings": warnings}
