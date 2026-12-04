# Complete workflow, step by step

This guide follows one uploaded dataset from selection through memory storage.
The application separates **state** (what is known), **agents** (decisions and
coordination), **tools** (bounded work), and **human approval** (permission to
execute proposed code).

## Starting state

Before a dataset is selected, the application has no workflow state. As soon as
the app starts, it creates the documented local directories and sets up logging.
No code is executed on application startup.

## Step 1: User uploads a CSV

The user selects a `.csv` file in Streamlit and clicks **Analyze dataset**. The
app enforces the configured upload-size limit, gives the local copy a unique
filename, and saves it in `datasets/`. It does not overwrite an existing
dataset.

The state contains:

```text
dataset_path        -> local CSV path
dataset_metadata    -> populated by inspection
current_step        -> dataset_analyzed
```

## Step 2: Dataset tool inspects the data

`tools/dataset_tool.py` opens the CSV with Pandas and calculates row and column
counts, data types, missing counts and percentages, unique counts, duplicate
rows, approximate memory usage, and possible target-column candidates. It does
not modify the input CSV.

The resulting `dataset_metadata` is displayed in the UI and is stored in the
session state. The state-update event records which fields changed. Raw CSV rows
are not sent to Ollama; examples of cell values are not copied into the workflow
audit log.

## Step 3: User chooses a target and task

The user selects the target column and explicitly chooses **classification** or
**regression**. The app checks that the target has at least two non-missing
values. It does not silently infer a task from a column's data type.

The state gains:

```text
target_column       -> user-selected column
problem_type        -> user-selected task
```

Both choices are recorded as a user-configuration event.

## Step 4: Manager starts the preparation graph

The user clicks **Create plan and generate artifacts**. The manager invokes the
LangGraph graph. The graph's state is shared between its nodes; each node returns
a partial update and the manager wrapper logs the changed field names.

Graph path:

```text
START -> planner -> code_generator -> reviewer -> END
```

The graph prepares artifacts only. It cannot approve or execute them.

## Step 5: Planner generates a visible plan

The planner sends the configured Ollama model the dataset dimensions, column
names/types, missing counts, selected target, and task type. It does not send
the dataset path or cell values. By default Ollama is expected at
`http://localhost:11434`; failures are surfaced rather than replaced with a
success-shaped fallback.

The state gains `plan` and `plan_explanation`. The plan describes dataset
inspection, code generation, reviews, separate approval gates, training,
reporting, and memory.

## Step 6: Code generator writes inspectable files

The code generator uses deterministic templates so that generated code is
predictable and can be inspected before use. It writes:

- `generated_code/eda.py`: descriptive statistics, missing values, numeric
  histograms, and a correlation heatmap.
- `generated_code/feature_engineering.py`: date components, median/mode
  imputation, categorical one-hot encoding, and an engineered CSV output.
- `generated_notebooks/model_training.ipynb`: a standalone training notebook.

The notebook includes dataset loading and summary, data cleaning, date feature
extraction, preprocessing, train/test splitting, explicit model choices,
training time and parameters, classification/regression metrics, model
comparison, feature importance, model persistence, and a final machine-readable
summary. It checks for XGBoost and skips it when it is not installed.

The state gains `generated_scripts`, `generated_notebooks`,
`approval_status`, and `execution_status`. The new approvals begin as
`pending`; generation never implies permission to run.

## Step 7: Reviewer checks source without execution

The reviewer uses Python's AST parser for scripts and checks each notebook code
cell. It reports syntax errors and a small set of operations/imports requiring
manual review. It does not run code, prove code safe, or replace human
inspection.

The state gains `review_results` for the EDA script, feature-engineering script,
and training notebook. A failed review blocks approval in the UI. Warnings are
shown even when basic checks pass.

## Step 8: User inspects, edits, approves, or rejects

The UI displays each script and notebook JSON. Users can edit source and click
**Save edits and run review again**. Saving re-runs static review and clears all
previous approvals, because approval only applies to the exact reviewed
artifact. A user can also reject a proposed artifact.

For each executable artifact, the state records one of:

```text
approval_status.<artifact> -> pending | approved | rejected | executed
```

Training has a separate choice: **Generate notebook only** or **Generate +
execute**. The notebook is available for download without execution.

## Step 9: Approved EDA execution

Only after the EDA script passes static checks and the user approves it can the
execution tool run it. The tool accepts only a `.py` file directly inside
`generated_code/`, launches it as a child Python process, applies a timeout, and
captures stdout, stderr, exit code, and timestamps.

The result is stored in `execution_status`; a JSON execution record is written
to `logs/`. Generated EDA plots are saved under `plots/`. The report is
refreshed after execution.

## Step 10: Approved feature-engineering execution

Feature engineering has its own independent review and approval. Its script
creates a separate engineered CSV; it does not overwrite the source dataset.
Execution status and output are logged. The user can download the engineered
CSV if the tool succeeded.

## Step 11: Notebook-only or approved training

For notebook-only use, the user downloads `model_training.ipynb` and can run it
in Jupyter outside the app. For in-app training, the notebook must pass review,
the user must choose **Generate + execute**, and the user must approve it.

`tools/model_training_tool.py` runs the notebook with `nbclient` from the
project directory. The notebook writes the best model to `models/`, plots to
`plots/`, and detailed metrics to `reports/training_results.json`. An executed
copy is saved separately so the reviewed source remains available.

Classification candidates are Logistic Regression, Random Forest, and
Gradient Boosting; regression candidates are Linear Regression, Random Forest,
and Gradient Boosting. XGBoost is included only when installed. Selection uses
weighted F1 for classification and R-squared for regression. The notebook
displays each model's parameters, training time, metrics, comparison, and
available feature importance. For binary classification it also saves a
confusion matrix and ROC curve.

The state gains:

```text
execution_status.training -> succeeded or failed with log details
model_results             -> comparison and selected-model metrics
best_model                -> selected estimator name
current_step              -> training_completed (only after success)
```

Failures remain visible and do not produce a success state.

## Step 12: Memory agent stores a successful run

Only a successful training run is stored. The memory agent prepares a compact
summary containing dataset dimensions, task, target, model, metrics, feature
names, successfully executed scripts, feature-engineering decisions, and
notebook metadata. It does not include raw CSV records. ChromaDB persists this summary under
`memory/chroma/`; similarity search uses a deterministic local token-hash
vector.

The state gains `memory_entries`, which includes the local ChromaDB record ID.
If memory storage fails, the error is surfaced; the application does not claim
that memory was updated.

## Step 13: Report generation

The report tool writes `reports/final_report.md` with dataset shape, column
types, missing values, EDA status, review outcomes, evaluated models, best
model and metrics, generated artifact paths, and memory status. The report is
refreshed after the EDA and feature-engineering phases and again after training
and memory updates.

## Audit trail and execution boundary

`logs/workflow.jsonl` records state-field changes and tool events. Execution
records capture stdout, stderr, status, timestamps, and log file paths. Dataset
rows are not written into the state-change audit events.

**Important:** approval is not an operating-system sandbox. Approved Python
runs with the permissions of the current user. Static review catches only
obvious patterns, so read every line before approving. For untrusted code, run
the project in a separately isolated environment and limit filesystem and
network permissions.