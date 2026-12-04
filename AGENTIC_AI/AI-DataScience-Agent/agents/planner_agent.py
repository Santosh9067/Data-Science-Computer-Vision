"""Use the configured local Ollama model to explain a visible execution plan."""

from typing import Any

from langchain_ollama import ChatOllama

from config import OLLAMA_BASE_URL, OLLAMA_MODEL


def create_plan(state: dict[str, Any]) -> dict[str, Any]:
    """Ask the local model for a short plan using schema-only dataset information."""
    metadata = state["dataset_metadata"]
    schema = [
        {"column": item["name"], "dtype": item["dtype"], "missing": item["missing_count"]}
        for item in metadata["columns"]
    ]
    llm = ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=0.2,
    )
    response = llm.invoke(
        [
            (
                "system",
                "You are a careful junior data-science planner. Explain a transparent "
                "workflow in plain language. Do not execute code or claim results. "
                "Use only the supplied schema and user-selected target.",
            ),
            (
                "human",
                f"Dataset shape: {metadata['rows']} rows by {metadata['columns_count']} columns\n"
                f"Schema: {schema}\n"
                f"Target: {state['target_column']}\n"
                f"Problem type: {state['problem_type']}\n"
                "Describe what the visible workflow will do and what requires approval.",
            ),
        ]
    )
    explanation = response.content
    if not isinstance(explanation, str):
        explanation = str(explanation)
    return {
        "plan": [
            "Inspect the uploaded CSV and selected target.",
            "Generate a standalone EDA script and review its source.",
            "Wait for approval before running EDA.",
            "Generate and review a feature-engineering script.",
            "Wait for approval before saving engineered features.",
            "Generate a standalone model-training notebook and review its code.",
            "Wait for approval before training and saving a model.",
            "Create a report and store a successful-run summary in local memory.",
        ],
        "plan_explanation": explanation,
    }
