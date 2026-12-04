"""CSV inspection and dataset metadata generation."""

from pathlib import Path
from typing import Any

import pandas as pd


def analyze_csv(dataset_path: str | Path) -> dict[str, Any]:
    """Read a CSV and return a JSON-serializable description of its shape and columns."""
    path = Path(dataset_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError("The selected CSV file does not exist.")
    if path.suffix.lower() != ".csv":
        raise ValueError("Only CSV datasets are supported.")

    frame = pd.read_csv(path, low_memory=False)
    if frame.empty:
        raise ValueError("The CSV has no data rows.")
    if len(frame.columns) == 0:
        raise ValueError("The CSV has no columns.")
    if frame.columns.duplicated().any():
        raise ValueError("The CSV contains duplicate column names; rename them before analysis.")

    columns = []
    for name in frame.columns:
        series = frame[name]
        columns.append(
            {
                "name": str(name),
                "dtype": str(series.dtype),
                "is_numeric": bool(pd.api.types.is_numeric_dtype(series)),
                "missing_count": int(series.isna().sum()),
                "missing_percent": round(float(series.isna().mean() * 100), 2),
                "unique_count": int(series.nunique(dropna=True)),
            }
        )

    candidates = []
    for column in columns:
        name = column["name"].lower()
        unique_count = column["unique_count"]
        if unique_count > 1 and (
            any(term in name for term in ("target", "label", "class", "outcome", "price"))
            or unique_count <= min(20, max(2, len(frame) // 5))
        ):
            candidates.append(column["name"])

    return {
        "path": str(path),
        "file_name": path.name,
        "rows": int(len(frame)),
        "columns_count": int(len(frame.columns)),
        "columns": columns,
        "candidate_target_columns": candidates,
        "duplicate_rows": int(frame.duplicated().sum()),
        "memory_usage_bytes": int(frame.memory_usage(deep=True).sum()),
    }