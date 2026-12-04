"""Prepare and store a concise summary after a successful training run."""

from typing import Any

from tools.memory_tool import store_successful_run


def remember_successful_run(state: dict[str, Any]) -> dict[str, Any]:
    """Store metadata and model metrics locally, without including raw dataset rows."""
    metadata = state["dataset_metadata"]
    numeric_count = sum(
        column["dtype"].startswith(("int", "float"))
        for column in metadata["columns"]
    )
    entry = {
        "dataset_type": "tabular CSV",
        "dataset_file": metadata["file_name"],
        "rows": metadata["rows"],
        "columns": metadata["columns_count"],
        "numeric_features": numeric_count,
        "problem_type": state["problem_type"],
        "target_column": state["target_column"],
        "best_model": state["best_model"],
        "metrics": state["model_results"].get("best_metrics", {}),
        "feature_names": state["model_results"].get("features", []),
        "successful_scripts": {
            name: path
            for name, path in state.get("generated_scripts", {}).items()
            if state.get("execution_status", {}).get(name, {}).get("status") == "succeeded"
        },
        "feature_engineering_decisions": [
            "Extract year, month, and day from date-like feature columns.",
            "Impute numeric features with the median and categorical features with the mode.",
            "One-hot encode categorical features while preserving the selected target.",
        ],
        "notebook_metadata": {
            "path": state.get("generated_notebooks", [""])[0],
            "target_column": state["target_column"],
            "problem_type": state["problem_type"],
        },
    }
    record_id = store_successful_run(entry)
    return {
        "memory_entries": [f"ChromaDB local record `{record_id}` stored successfully."],
        "current_step": "memory_updated",
    }
