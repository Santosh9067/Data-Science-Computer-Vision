# Architecture (beginner-friendly)

## What is an agent?

An agent is the decision-making part of the application. It receives the current
workflow state, interprets the task, and chooses the next bounded step. The
planner uses the configured Ollama chat model to explain a plan. The code
generator writes known, inspectable templates; it does not ask a model to invent
arbitrary executable Python. The reviewer performs static checks only.

## What is a tool?

A tool is a normal Python function with a limited job. Dataset inspection reads
CSV metadata; EDA and feature-engineering tools create scripts; the notebook tool
creates a Jupyter notebook; execution tools run only explicitly approved local
artifacts; reporting and memory tools save their results. Tools perform work but
do not make approval decisions.

## What is state?

State is a typed dictionary shared by LangGraph nodes and the Streamlit interface.
It contains the dataset path and metadata, selected target and task, plan,
generated artifact paths, review findings, approvals, execution logs, model
results, report path, and memory updates. Nodes return partial updates so it is
clear which fields changed. Each workflow update is recorded in
`logs/workflow.jsonl`; execution output is stored separately in `logs/`.

The state is kept in Streamlit's session state while the browser session is
active. Files and logs persist locally between sessions.

## What is planning and orchestration?

The manager agent runs a LangGraph sequence:

`planner -> code_generator -> reviewer`

The planner explains the proposed analysis. The code generator writes the EDA
script, feature-engineering script, and independent training notebook. The
reviewer parses the Python source and notebook code cells and reports syntax or
basic unsafe-operation findings. It never runs code. LangGraph is used for
preparation; Streamlit stops at each human decision before calling execution
tools.

## What is human approval?

The UI shows the complete source and review warnings. Users can edit and re-review
the files, approve them, or reject them. Editing clears prior approvals, because
approval applies only to the exact reviewed artifact. EDA, feature engineering,
and notebook execution each have a separate approval gate. The notebook can
also be generated and downloaded without running it.

Approval is not a security sandbox. Approved code runs as the current operating
system user and may have that user's filesystem and network permissions. Static
review is heuristic; inspect code before approval.

## What is memory?

After successful training, the memory agent stores a summary (dataset dimensions,
task type, selected model, metrics, and feature names) in a local persistent
ChromaDB collection. It does not store raw CSV rows. A deterministic local
token-hash vector supports similarity search without downloading an embedding
model or sending memory to a hosted service.

## Local storage

- `datasets/`: uploaded source CSV and approved engineered data
- `generated_code/`: generated Python scripts
- `generated_notebooks/`: training notebook and its executed copy
- `plots/`: EDA and training plots
- `models/`: serialized best model
- `reports/`: final Markdown report and training results JSON
- `memory/chroma/`: persistent local vector database
- `logs/`: application, workflow audit, and execution logs
- `.streamlit/config.toml`: local-only web binding and disabled usage statistics

All paths are rooted at this project directory. Ollama defaults to a local
endpoint; if `OLLAMA_BASE_URL` is changed, schema metadata is sent to that
configured server.