"""Streamlit interface for the transparent, approval-gated data-science workflow."""

from pathlib import Path
from uuid import uuid4

import nbformat
import pandas as pd
import streamlit as st

from agents.manager_agent import prepare_artifacts
from agents.memory_agent import remember_successful_run
from config import BASE_DIR, MAX_UPLOAD_MB, OLLAMA_MODEL, ensure_project_directories
from tools.audit_tool import log_state_update
from tools.execution_tool import execute_approved_script
from tools.model_training_tool import execute_approved_notebook
from tools.report_tool import generate_report
from tools.review_tool import review_notebook, review_script
from tools.dataset_tool import analyze_csv
from tools.memory_tool import search_memory


def _update_state(state: dict, node: str, updates: dict) -> None:
    """Apply and audit one explicit workflow state update."""
    state.update(updates)
    log_state_update(node, updates)


def _show_review(label: str, review: dict) -> None:
    """Render a review result and its warnings before approval is offered."""
    if review.get("passed"):
        st.success(f"{label}: syntax and basic static checks passed.")
    else:
        st.error(f"{label}: execution is blocked until review errors are addressed.")
    for error in review.get("errors", []):
        st.write(f"- Error: {error}")
    for warning in review.get("warnings", []):
        st.warning(warning)


ensure_project_directories()
st.set_page_config(page_title="AI Data Science Assistant", layout="wide")
st.title("AI Data Science Assistant")
st.caption(
    "A transparent, local-first learning workflow. The agent plans; tools do the work; "
    "you inspect and approve every generated artifact before execution."
)
st.info(
    f"Ollama model: `{OLLAMA_MODEL}`. Only schema metadata (not CSV rows) is sent "
    "to the configured Ollama endpoint for planning. Default endpoint is local."
)

if "workflow" not in st.session_state:
    st.session_state.workflow = {}
state = st.session_state.workflow

with st.sidebar:
    st.header("Past run memory")
    memory_query = st.text_input("Search local ChromaDB")
    if st.button("Search memory") and memory_query.strip():
        try:
            matches = search_memory(memory_query)
        except ImportError as error:
            matches = None
            st.error(f"ChromaDB could not load its native storage dependency: {error}")
        if matches:
            for match in matches:
                st.json(match)
        elif matches is not None:
            st.caption("No matching stored runs yet.")
    st.caption(f"Upload limit: {MAX_UPLOAD_MB} MB")
    st.caption("All project files, logs, plots, models, and memory are stored locally.")

st.header("1. Upload and understand a CSV")
uploaded = st.file_uploader("Choose a CSV dataset", type=["csv"])
if uploaded is not None:
    if uploaded.size > MAX_UPLOAD_MB * 1024 * 1024:
        st.error(f"File exceeds the configured {MAX_UPLOAD_MB} MB upload limit.")
    elif st.button("Analyze dataset", type="primary"):
        requested_stem = Path(uploaded.name).stem
        safe_stem = "".join(
            character if character.isalnum() or character in "-_." else "_"
            for character in requested_stem
        ).strip(" .") or "dataset"
        dataset_path = BASE_DIR / "datasets" / f"{safe_stem}_{uuid4().hex[:8]}.csv"
        dataset_path.write_bytes(uploaded.getvalue())
        try:
            metadata = analyze_csv(dataset_path)
        except (pd.errors.ParserError, UnicodeDecodeError, OSError, ValueError) as error:
            st.error(f"Could not analyze the uploaded CSV: {error}")
            metadata = None
        if metadata is not None:
            state.clear()
            state.update(
                {
                    "dataset_path": str(dataset_path),
                    "dataset_metadata": metadata,
                    "current_step": "dataset_analyzed",
                    "plan": [],
                    "generated_scripts": {},
                    "generated_notebooks": [],
                    "review_results": {},
                    "approval_status": {},
                    "execution_status": {},
                    "model_results": {},
                    "memory_entries": [],
                    "execution_logs": [],
                }
            )
            log_state_update("dataset_tool", state)
            st.success("CSV saved locally and analyzed.")

if state.get("dataset_metadata"):
    metadata = state["dataset_metadata"]
    st.write(f"**Dataset:** `{metadata['file_name']}`")
    st.write(f"**Rows:** {metadata['rows']}  ·  **Columns:** {metadata['columns_count']}  ·  **Duplicates:** {metadata['duplicate_rows']}")
    st.dataframe(pd.DataFrame(metadata["columns"]), use_container_width=True)
    st.json({"candidate_target_columns": metadata["candidate_target_columns"]})

    column_names = [column["name"] for column in metadata["columns"]]
    suggested_target = next(
        (name for name in metadata["candidate_target_columns"] if name in column_names),
        column_names[-1],
    )
    target_column = st.selectbox(
        "Select the target column",
        column_names,
        index=column_names.index(suggested_target),
        key="selected_target",
    )
    problem_type = st.selectbox(
        "Select the prediction task",
        ["classification", "regression"],
        help="Choose the task type explicitly; it is not guessed from the target.",
        key="selected_problem_type",
    )
    target_metadata = next(column for column in metadata["columns"] if column["name"] == target_column)
    if target_metadata["unique_count"] < 2:
        st.error("The selected target has fewer than two distinct non-missing values.")
    invalid_regression_target = (
        problem_type == "regression" and not target_metadata["is_numeric"]
    )
    if invalid_regression_target:
        st.error("Regression requires a numeric target column.")
    if st.button(
        "Create plan and generate artifacts",
        disabled=target_metadata["unique_count"] < 2 or invalid_regression_target,
    ):
        state["target_column"] = target_column
        state["problem_type"] = problem_type
        state["approval_status"] = {}
        log_state_update(
            "user_configuration",
            {
                "target_column": target_column,
                "problem_type": problem_type,
                "approval_status": state["approval_status"],
            },
        )
        with st.spinner("Planner is consulting the configured Ollama model; artifacts are being generated and reviewed..."):
            state = prepare_artifacts(state)
            st.session_state.workflow = state
        st.success("Plan, scripts, notebook, and static review are ready.")

if state.get("plan"):
    st.header("2. Visible execution plan")
    for index, step in enumerate(state["plan"], start=1):
        st.write(f"{index}. {step}")
    with st.expander("Planner explanation", expanded=True):
        st.write(state.get("plan_explanation", ""))
    st.caption(f"Current workflow step: `{state.get('current_step', 'unknown')}`")

    st.header("3. Inspect and edit generated code")
    scripts = state.get("generated_scripts", {})
    notebook_paths = state.get("generated_notebooks", [])
    notebook_path = Path(notebook_paths[0]) if notebook_paths else None
    edits = {}
    with st.expander("EDA script", expanded=True):
        edits["eda"] = st.text_area(
            "generated_code/eda.py",
            Path(scripts["eda"]).read_text(encoding="utf-8"),
            height=300,
            key="edit_eda",
        )
        _show_review("EDA script review", state["review_results"]["eda"])
    with st.expander("Feature-engineering script"):
        edits["feature_engineering"] = st.text_area(
            "generated_code/feature_engineering.py",
            Path(scripts["feature_engineering"]).read_text(encoding="utf-8"),
            height=300,
            key="edit_feature_engineering",
        )
        _show_review(
            "Feature-engineering review",
            state["review_results"]["feature_engineering"],
        )
    with st.expander("Training notebook source"):
        notebook_text = notebook_path.read_text(encoding="utf-8")
        edited_notebook = st.text_area(
            "generated_notebooks/model_training.ipynb (JSON)",
            notebook_text,
            height=300,
            key="edit_training_notebook",
        )
        _show_review(
            "Training notebook review",
            state["review_results"]["training_notebook"],
        )
        st.download_button(
            "Download standalone training notebook",
            data=notebook_text,
            file_name="model_training.ipynb",
            mime="application/x-ipynb+json",
        )

    if st.button("Save edits and run review again"):
        parsed_notebook = nbformat.reads(edited_notebook, as_version=4)
        nbformat.validate(parsed_notebook)
        for key in ("eda", "feature_engineering"):
            Path(scripts[key]).write_text(edits[key], encoding="utf-8")
            state["review_results"][key] = review_script(scripts[key])
        nbformat.write(parsed_notebook, notebook_path)
        state["review_results"]["training_notebook"] = review_notebook(notebook_path)
        state["approval_status"] = {
            "eda": "pending",
            "feature_engineering": "pending",
            "training": "pending",
        }
        _update_state(
            state,
            "reviewer",
            {"review_results": state["review_results"], "approval_status": state["approval_status"]},
        )
        st.success("Edits saved. Previous approvals were cleared; review the new results.")

    st.header("4. Human approval and execution")
    approval_status = state.setdefault("approval_status", {})
    execution_status = state.setdefault("execution_status", {})

    training_mode = st.radio(
        "Training action",
        ["Generate notebook only", "Generate + execute"],
        horizontal=True,
        help="Notebook generation is already complete. Execution is available only in the second mode.",
    )
    approval_items = [
        ("eda", "EDA script"),
        ("feature_engineering", "Feature-engineering script"),
    ]
    if training_mode == "Generate + execute":
        approval_items.append(("training", "model-training notebook"))
    for key, label in approval_items:
        review_key = "training_notebook" if key == "training" else key
        review = state["review_results"][review_key]
        if not review["passed"]:
            st.error(f"{label} cannot be approved while static review has errors.")
            continue
        if approval_status.get(key) == "rejected":
            st.warning(f"{label} was rejected. Edit and re-review it to clear this decision.")
            continue
        if approval_status.get(key) != "approved":
            approve_col, reject_col = st.columns(2)
            if approve_col.button(f"Approve {label}", key=f"approve_{key}"):
                approval_status[key] = "approved"
                _update_state(
                    state,
                    "human_approval",
                    {"approval_status": approval_status, "current_step": f"{key}_approved"},
                )
                st.success(f"{label} approved. Approval applies only to the reviewed artifact.")
            if reject_col.button(f"Reject {label}", key=f"reject_{key}"):
                approval_status[key] = "rejected"
                _update_state(
                    state,
                    "human_rejection",
                    {"approval_status": approval_status, "current_step": f"{key}_rejected"},
                )
                st.warning(f"{label} rejected. It will not be executed.")
        else:
            st.success(f"{label} approved; execution has not happened yet.")

    if approval_status.get("eda") == "approved":
        if st.button("Run approved EDA script"):
            with st.spinner("Running the approved EDA script..."):
                outcome = execute_approved_script(scripts["eda"], approved=True)
            execution_status["eda"] = outcome
            approval_status["eda"] = "executed"
            state["execution_logs"] = state.get("execution_logs", []) + [outcome["log_path"]]
            eda_step = "eda_completed" if outcome["status"] == "succeeded" else "eda_failed"
            _update_state(
                state,
                "execution_tool",
                {"execution_status": execution_status, "approval_status": approval_status, "current_step": eda_step},
            )
            st.success("EDA script finished." if outcome["status"] == "succeeded" else "EDA script did not finish successfully.")
            st.code(outcome.get("stdout", "") + outcome.get("stderr", ""))
            report_path = generate_report(state)
            _update_state(
                state,
                "report_tool",
                {"report_path": str(report_path), "current_step": "report_generated"},
            )

    feature_output = BASE_DIR / "datasets" / f"{Path(state['dataset_path']).stem}_features.csv"
    if approval_status.get("feature_engineering") == "approved":
        if st.button("Run approved feature-engineering script"):
            with st.spinner("Running the approved feature-engineering script..."):
                outcome = execute_approved_script(scripts["feature_engineering"], approved=True)
            execution_status["feature_engineering"] = outcome
            approval_status["feature_engineering"] = "executed"
            state["execution_logs"] = state.get("execution_logs", []) + [outcome["log_path"]]
            feature_step = (
                "feature_engineering_completed"
                if outcome["status"] == "succeeded"
                else "feature_engineering_failed"
            )
            _update_state(
                state,
                "execution_tool",
                {"execution_status": execution_status, "approval_status": approval_status, "current_step": feature_step},
            )
            st.success("Feature engineering completed." if outcome["status"] == "succeeded" else "Feature engineering failed.")
            st.code(outcome.get("stdout", "") + outcome.get("stderr", ""))
            if outcome["status"] == "succeeded" and feature_output.is_file():
                st.download_button(
                    "Download engineered dataset",
                    feature_output.read_bytes(),
                    file_name=feature_output.name,
                    mime="text/csv",
                )
            report_path = generate_report(state)
            _update_state(
                state,
                "report_tool",
                {"report_path": str(report_path), "current_step": "report_generated"},
            )

    if training_mode == "Generate + execute" and approval_status.get("training") == "approved":
        if st.button("Run approved training notebook"):
            with st.spinner("Executing the approved notebook. Training time depends on dataset size."):
                outcome = execute_approved_notebook(notebook_path, approved=True)
            execution_status["training"] = outcome
            approval_status["training"] = "executed"
            state["execution_logs"] = state.get("execution_logs", []) + [outcome["log_path"]]
            if outcome["status"] == "succeeded":
                model_results = outcome["model_results"]
                state["model_results"] = model_results
                state["best_model"] = model_results["best_model"]
                _update_state(
                    state,
                    "training_execution",
                    {
                        "model_results": model_results,
                        "best_model": state["best_model"],
                        "execution_status": execution_status,
                        "approval_status": approval_status,
                        "current_step": "training_completed",
                    },
                )
                try:
                    memory_update = remember_successful_run(state)
                except ImportError as error:
                    _update_state(
                        state,
                        "memory_agent",
                        {"memory_error": str(error), "current_step": "memory_failed"},
                    )
                    st.error(
                        "Training succeeded, but ChromaDB could not load its native "
                        f"storage dependency. Ask your administrator to repair the approved "
                        f"runtime: {error}"
                    )
                else:
                    _update_state(state, "memory_agent", memory_update)
                report_path = generate_report(state)
                _update_state(state, "report_tool", {"report_path": str(report_path), "current_step": "report_generated"})
                st.success(f"Training completed. Best model: {state['best_model']}")
            else:
                _update_state(
                    state,
                    "training_execution",
                    {"execution_status": execution_status, "approval_status": approval_status, "current_step": "training_failed"},
                )
                st.error(outcome.get("error", "Notebook execution failed."))

    for key, outcome in execution_status.items():
        with st.expander(f"{key.replace('_', ' ').title()} execution log"):
            st.json(outcome)

    report_file = BASE_DIR / "reports" / "final_report.md"
    if report_file.is_file():
        st.header("5. Report")
        st.download_button(
            "Download final report",
            report_file.read_text(encoding="utf-8"),
            file_name="final_report.md",
            mime="text/markdown",
        )
        if state.get("model_results"):
            st.subheader("Model comparison results")
            st.dataframe(
                pd.DataFrame(state["model_results"].get("models", [])).drop(
                    columns=["parameters"], errors="ignore"
                ),
                use_container_width=True,
            )
            st.write(f"Best model: **{state.get('best_model')}**")

st.divider()
st.caption(
    "Approval is not a security sandbox: scripts run as your user with access available "
    "to the Python process. Static review is heuristic. Inspect all source before approval."
)