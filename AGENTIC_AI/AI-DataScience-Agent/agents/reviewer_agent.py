"""Review generated artifacts without running them."""

from pathlib import Path
from typing import Any

from tools.review_tool import review_notebook, review_script


def review_artifacts(state: dict[str, Any]) -> dict[str, Any]:
    """Run syntax and basic unsafe-operation checks for each generated artifact."""
    reviews: dict[str, dict[str, Any]] = {}
    for label, script_path in state["generated_scripts"].items():
        reviews[label] = review_script(script_path)
    notebook_path = Path(state["generated_notebooks"][0])
    reviews["training_notebook"] = review_notebook(notebook_path)
    return {"review_results": reviews, "current_step": "artifacts_reviewed"}