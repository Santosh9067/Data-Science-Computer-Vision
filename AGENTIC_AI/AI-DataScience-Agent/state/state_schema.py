"""Typed shared state passed between LangGraph nodes."""

from typing import Any, TypedDict


class AssistantState(TypedDict, total=False):
    """Workflow memory; nodes add explicit, inspectable updates to this mapping."""

    dataset_path: str
    dataset_metadata: dict[str, Any]
    target_column: str
    problem_type: str
    plan: list[str]
    plan_explanation: str
    generated_scripts: dict[str, str]
    generated_notebooks: list[str]
    review_results: dict[str, dict[str, Any]]
    approval_status: dict[str, str]
    execution_status: dict[str, dict[str, Any]]
    model_results: dict[str, Any]
    best_model: str
    report_path: str
    memory_entries: list[str]
    memory_error: str
    current_step: str
    execution_logs: list[str]
