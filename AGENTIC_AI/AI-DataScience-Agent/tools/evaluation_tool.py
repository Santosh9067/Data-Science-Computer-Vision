"""Load and format metrics produced by the independent training notebook."""

import json
from pathlib import Path
from typing import Any


def load_training_results(results_path: str | Path) -> dict[str, Any]:
    """Read the notebook's machine-readable result file."""
    path = Path(results_path)
    if not path.is_file():
        raise FileNotFoundError(f"Training results were not found: {path}")
    results = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(results, dict) or "best_model" not in results:
        raise ValueError("Training results do not contain a best-model summary.")
    return results
