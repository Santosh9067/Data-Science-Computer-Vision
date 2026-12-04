"""Project paths and environment-backed settings."""

import logging
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
EXECUTION_TIMEOUT_SECONDS = int(os.getenv("EXECUTION_TIMEOUT_SECONDS", "300"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "100"))

DIRECTORIES = (
    "agents",
    "datasets",
    "docs",
    "generated_code",
    "generated_notebooks",
    "logs",
    "memory",
    "models",
    "plots",
    "reports",
    "state",
    "tools",
)


def ensure_project_directories() -> None:
    """Create the documented local storage directories when the app starts."""
    for directory in DIRECTORIES:
        (BASE_DIR / directory).mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(BASE_DIR / "logs" / "application.log"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
