"""Create deterministic scripts and notebooks that remain inspectable before execution."""

from pathlib import Path
from typing import Any

from config import BASE_DIR
from tools.eda_tool import generate_eda_script
from tools.feature_engineering_tool import generate_feature_engineering_script
from tools.notebook_generation_tool import generate_training_notebook


def generate_artifacts(state: dict[str, Any]) -> dict[str, Any]:
    """Write all proposed code artifacts using fixed, auditable templates."""
    dataset_path = Path(state["dataset_path"])
    scripts_dir = BASE_DIR / "generated_code"
    scripts_dir.mkdir(parents=True, exist_ok=True)

    eda_path = scripts_dir / "eda.py"
    eda_path.write_text(
        generate_eda_script(dataset_path, BASE_DIR / "plots"),
        encoding="utf-8",
    )
    engineered_path = BASE_DIR / "datasets" / f"{dataset_path.stem}_features.csv"
    feature_path = scripts_dir / "feature_engineering.py"
    feature_path.write_text(
        generate_feature_engineering_script(
            dataset_path,
            engineered_path,
            state["target_column"],
        ),
        encoding="utf-8",
    )
    notebook_path = generate_training_notebook(
        dataset_path,
        state["target_column"],
        state["problem_type"],
    )
    return {
        "generated_scripts": {
            "eda": str(eda_path),
            "feature_engineering": str(feature_path),
        },
        "generated_notebooks": [str(notebook_path)],
        "approval_status": {"eda": "pending", "feature_engineering": "pending", "training": "pending"},
        "execution_status": {},
        "current_step": "artifacts_generated",
    }