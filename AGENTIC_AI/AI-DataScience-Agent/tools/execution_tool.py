"""Run only explicitly approved generated artifacts and capture their output."""

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from config import BASE_DIR, EXECUTION_TIMEOUT_SECONDS
from tools.audit_tool import log_tool_result


def execute_approved_script(script_path: str | Path, approved: bool) -> dict[str, Any]:
    """Execute a reviewed script in a subprocess after an explicit user approval."""
    path = Path(script_path).resolve()
    allowed_root = (BASE_DIR / "generated_code").resolve()
    if not approved:
        raise PermissionError("Execution requires explicit user approval.")
    if path.parent != allowed_root or path.suffix != ".py" or not path.is_file():
        raise ValueError("Only Python scripts directly inside generated_code may run.")

    started = datetime.now(timezone.utc)
    try:
        result = subprocess.run(
            [sys.executable, str(path)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=EXECUTION_TIMEOUT_SECONDS,
            check=False,
        )
        outcome = {
            "status": "succeeded" if result.returncode == 0 else "failed",
            "return_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "started_at": started.isoformat(),
            "finished_at": datetime.now(timezone.utc).isoformat(),
        }
    except subprocess.TimeoutExpired as error:
        stdout = error.stdout.decode(errors="replace") if isinstance(error.stdout, bytes) else error.stdout
        stderr = error.stderr.decode(errors="replace") if isinstance(error.stderr, bytes) else error.stderr
        outcome = {
            "status": "timed_out",
            "return_code": None,
            "stdout": stdout or "",
            "stderr": stderr or "",
            "started_at": started.isoformat(),
            "finished_at": datetime.now(timezone.utc).isoformat(),
        }

    log_path = BASE_DIR / "logs" / (
        f"{path.stem}_{started.strftime('%Y%m%dT%H%M%S')}_{uuid4().hex[:6]}.json"
    )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(outcome, indent=2), encoding="utf-8")
    outcome["log_path"] = str(log_path)
    log_tool_result("execute_approved_script", {"path": str(path), **outcome})
    return outcome