"""Execute a reviewed Jupyter notebook only after explicit approval."""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError, DeadKernelError

from config import BASE_DIR, EXECUTION_TIMEOUT_SECONDS
from tools.audit_tool import log_tool_result


def _register_project_kernel() -> tuple[str, str | None]:
    """Make nbclient launch the same Python environment that runs the Streamlit app."""
    data_directory = BASE_DIR / "generated_notebooks"
    kernel_directory = data_directory / "kernels" / "ai_data_science_agent"
    kernel_directory.mkdir(parents=True, exist_ok=True)
    kernel_spec = {
        "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
        "display_name": "AI Data Science Agent (project environment)",
        "language": "python",
    }
    (kernel_directory / "kernel.json").write_text(
        json.dumps(kernel_spec, indent=2),
        encoding="utf-8",
    )
    previous_path = os.environ.get("JUPYTER_PATH")
    search_paths = [str(data_directory)]
    if previous_path:
        search_paths.append(previous_path)
    os.environ["JUPYTER_PATH"] = os.pathsep.join(search_paths)
    return "ai_data_science_agent", previous_path


def execute_approved_notebook(
    notebook_path: str | Path, approved: bool
) -> dict[str, Any]:
    """Run an approved project notebook and collect its saved training summary."""
    path = Path(notebook_path).resolve()
    allowed_root = (BASE_DIR / "generated_notebooks").resolve()
    if not approved:
        raise PermissionError("Notebook execution requires explicit user approval.")
    if path.parent != allowed_root or path.suffix != ".ipynb" or not path.is_file():
        raise ValueError("Only notebooks directly inside generated_notebooks may run.")

    started = datetime.now(timezone.utc)
    outcome: dict[str, Any] = {"status": "succeeded", "started_at": started.isoformat()}
    try:
        notebook = nbformat.read(path, as_version=4)
        kernel_name, previous_jupyter_path = _register_project_kernel()
        client = NotebookClient(
            notebook,
            timeout=EXECUTION_TIMEOUT_SECONDS,
            kernel_name=kernel_name,
            resources={"metadata": {"path": str(BASE_DIR)}},
        )
        try:
            client.execute()
        finally:
            if previous_jupyter_path is None:
                os.environ.pop("JUPYTER_PATH", None)
            else:
                os.environ["JUPYTER_PATH"] = previous_jupyter_path
        executed_path = allowed_root / "model_training_executed.ipynb"
        nbformat.write(notebook, executed_path)
        result_path = BASE_DIR / "reports" / "training_results.json"
        if not result_path.is_file():
            raise FileNotFoundError("Notebook finished without writing training_results.json.")
        outcome["model_results"] = json.loads(result_path.read_text(encoding="utf-8"))
        outcome["executed_notebook"] = str(executed_path)
    except (CellExecutionError, DeadKernelError, TimeoutError, FileNotFoundError, ValueError) as error:
        outcome.update({"status": "failed", "error": str(error)})

    outcome["finished_at"] = datetime.now(timezone.utc).isoformat()
    log_path = BASE_DIR / "logs" / (
        f"training_{started.strftime('%Y%m%dT%H%M%S')}_{uuid4().hex[:6]}.json"
    )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(outcome, indent=2, default=str), encoding="utf-8")
    outcome["log_path"] = str(log_path)
    log_tool_result("execute_approved_notebook", {"path": str(path), **outcome})
    return outcome
