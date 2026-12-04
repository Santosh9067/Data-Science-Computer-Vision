"""Generate a human-readable report from inspected data and execution results."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import BASE_DIR


def generate_report(state: dict[str, Any]) -> Path:
    """Write a Markdown report summarizing all completed, auditable artifacts."""
    metadata = state.get("dataset_metadata", {})
    model_results = state.get("model_results", {})
    columns = metadata.get("columns", [])
    missing = [
        f"- {column['name']}: {column['missing_count']} ({column['missing_percent']}%)"
        for column in columns
        if column.get("missing_count", 0)
    ]
    artifact_lines = [
        f"- {name}: `{path}`"
        for name, path in state.get("generated_scripts", {}).items()
    ]
    artifact_lines.extend(
        f"- Notebook: `{path}`"
        for path in state.get("generated_notebooks", [])
    )
    metric_lines = [
        f"- {key}: {value}"
        for key, value in model_results.get("best_metrics", {}).items()
    ]
    review_lines = []
    for artifact, review in state.get("review_results", {}).items():
        review_lines.append(
            f"- {artifact}: {'passed' if review.get('passed') else 'needs attention'}"
        )
    memory_error = state.get("memory_error")
    report = f"""# Data Science Run Report

Generated: {datetime.now(timezone.utc).isoformat()}

## Dataset Summary

- File: `{metadata.get('file_name', 'Unknown')}`
- Shape: {metadata.get('rows', 'Unknown')} rows x {metadata.get('columns_count', 'Unknown')} columns
- Duplicate rows: {metadata.get('duplicate_rows', 'Unknown')}
- Target: `{state.get('target_column', 'Not selected')}`
- Problem type: {state.get('problem_type', 'Not selected')}

### Column types

{chr(10).join(f"- `{column['name']}`: {column['dtype']}" for column in columns) or '- Not available'}

### Missing values

{chr(10).join(missing) or '- No missing values detected'}

## EDA Findings

- Candidate target columns: {', '.join(metadata.get('candidate_target_columns', [])) or 'None detected'}
- EDA execution status: {state.get('execution_status', {}).get('eda', {}).get('status', 'Not executed')}
- Review results: {chr(10).join(review_lines) or '- Not reviewed'}

## Models Evaluated

{chr(10).join(f"- {row.get('model')}: {row.get('training_seconds', 'n/a')} seconds" for row in model_results.get('models', [])) or '- Training not executed'}

## Best Model

- Model: {model_results.get('best_model', state.get('best_model', 'Not trained'))}
- Selection metric: {model_results.get('selection_metric', 'n/a')}

{chr(10).join(metric_lines) or '- Metrics unavailable'}

## Generated Artifacts

{chr(10).join(artifact_lines) or '- No artifacts generated'}

- Report: `{BASE_DIR / 'reports' / 'final_report.md'}`
- Execution logs: `{BASE_DIR / 'logs'}`
- Plots: `{BASE_DIR / 'plots'}`
- Trained model: `{BASE_DIR / 'models' / 'best_model.joblib'}`

## Memory Updates

{chr(10).join(f"- {entry}" for entry in state.get('memory_entries', [])) or '- No successful run stored yet'}
{f'- Memory error: {memory_error}' if memory_error else ''}
"""
    report_path = BASE_DIR / "reports" / "final_report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    return report_path