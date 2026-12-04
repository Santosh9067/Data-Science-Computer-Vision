"""Create a standalone, inspectable feature-engineering script."""

from pathlib import Path


def generate_feature_engineering_script(
    dataset_path: str | Path, output_path: str | Path, target_column: str
) -> str:
    """Return source that imputes values, expands date fields, and encodes categories."""
    return f'''"""Generated feature-engineering script. Review before approving execution."""
from pathlib import Path

import pandas as pd

DATA_PATH = Path({repr(str(Path(dataset_path).resolve()))})
OUTPUT_PATH = Path({repr(str(Path(output_path).resolve()))})
TARGET_COLUMN = {target_column!r}
data = pd.read_csv(DATA_PATH, low_memory=False)
if TARGET_COLUMN not in data.columns:
    raise KeyError(f"Target column {{TARGET_COLUMN!r}} was not found.")
data = data.dropna(subset=[TARGET_COLUMN]).copy()

date_columns = [
    column for column in data.columns
    if column != TARGET_COLUMN
    and any(token in str(column).lower() for token in ("date", "time", "timestamp"))
]
for column in date_columns:
    parsed = pd.to_datetime(data[column], errors="coerce")
    if parsed.notna().any():
        data[f"{{column}}_year"] = parsed.dt.year
        data[f"{{column}}_month"] = parsed.dt.month
        data[f"{{column}}_day"] = parsed.dt.day
        data = data.drop(columns=[column])

numeric_columns = [
    column for column in data.select_dtypes(include="number").columns
    if column != TARGET_COLUMN
]
for column in numeric_columns:
    median = data[column].median()
    if pd.isna(median):
        median = 0
    data[column] = data[column].fillna(median)

categorical_columns = [
    column for column in data.select_dtypes(exclude="number").columns
    if column != TARGET_COLUMN
]
for column in categorical_columns:
    mode = data[column].mode(dropna=True)
    fill_value = mode.iloc[0] if not mode.empty else "(missing)"
    data[column] = data[column].fillna(fill_value)

data = pd.get_dummies(data, columns=categorical_columns, dummy_na=False, dtype=int)
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
data.to_csv(OUTPUT_PATH, index=False)
print(f"Rows: {{len(data)}} | Engineered columns: {{len(data.columns)}}")
print("Saved engineered dataset to:", OUTPUT_PATH)
'''
