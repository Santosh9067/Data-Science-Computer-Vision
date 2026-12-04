"""Create a transparent, standalone exploratory-data-analysis script."""

from pathlib import Path


def generate_eda_script(dataset_path: str | Path, output_dir: str | Path) -> str:
    """Return Python source for summary tables and EDA plots."""
    data_literal = repr(str(Path(dataset_path).resolve()))
    output_literal = repr(str(Path(output_dir).resolve()))
    return f'''"""Generated EDA script. Review this file before approving execution."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

DATA_PATH = Path({data_literal})
OUTPUT_DIR = Path({output_literal})
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

data = pd.read_csv(DATA_PATH, low_memory=False)
print(f"Rows: {{len(data)}} | Columns: {{len(data.columns)}}")
print("\\nColumn types:")
print(data.dtypes.to_string())
print("\\nMissing values:")
print(data.isna().sum().sort_values(ascending=False).to_string())
print("\\nSummary statistics:")
print(data.describe(include="all").transpose().to_string())
print("\\nDuplicate rows:", int(data.duplicated().sum()))

numeric = data.select_dtypes(include="number")
for column in numeric.columns:
    figure, axis = plt.subplots(figsize=(8, 4))
    sns.histplot(data[column].dropna(), kde=True, ax=axis)
    axis.set_title(f"Distribution: {{column}}")
    figure.tight_layout()
    figure.savefig(OUTPUT_DIR / f"histogram_{{column}}.png")
    plt.close(figure)

if len(numeric.columns) >= 2:
    figure, axis = plt.subplots(figsize=(10, 8))
    sns.heatmap(numeric.corr(), cmap="coolwarm", center=0, ax=axis)
    axis.set_title("Numeric feature correlation")
    figure.tight_layout()
    figure.savefig(OUTPUT_DIR / "correlation_heatmap.png")
    plt.close(figure)

print("\\nEDA plots saved to:", OUTPUT_DIR)
'''