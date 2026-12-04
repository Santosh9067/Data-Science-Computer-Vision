# AI Data Science Assistant

A transparent, local-first Streamlit application that helps inspect a CSV, plan an
analysis, review generated code, and train baseline machine-learning models only
after explicit approval.

## Requirements

- Python 3.10 or newer
- [Ollama](https://ollama.com/) running locally
- The configured Ollama model (default: `qwen2.5-coder:7b`)

Streamlit listens only on `127.0.0.1`; the app is not exposed to other devices
on the network by default.

## PowerShell setup

From this directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama pull qwen2.5-coder:7b
streamlit run app.py
```

If PowerShell says `python` is not recognized after activation, use the venv
interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Use `-r` to install a requirements file. If Windows Application Control blocks
Python or pip, ask your administrator for an approved installation method; this
project does not bypass device policy.

## Workflow

1. Upload a CSV; it is saved under `datasets/` and analyzed locally.
2. Select the target column and classification or regression task.
3. The Ollama planner explains a plan. Only schema metadata is sent to the
   configured Ollama endpoint, which defaults to `http://localhost:11434`.
4. Inspect, edit, or reject the generated EDA script, feature-engineering script,
   and training notebook. Static checks do not execute code.
5. Explicitly approve an artifact before running it.
6. Review logs, plots, model comparisons, the saved model, report, and local
   ChromaDB memory.

Set `OLLAMA_MODEL`, `OLLAMA_BASE_URL`, `EXECUTION_TIMEOUT_SECONDS`, and
`MAX_UPLOAD_MB` in the environment to change the defaults. The base URL can be
changed for a trusted Ollama server; do not send sensitive schema information to
an endpoint you do not control.

## Important safety limitation

Approval is a workflow gate, not an operating-system sandbox. Executed Python
runs with the permissions of the current user. Static review is heuristic and
cannot prove code safe. Read every generated or edited code cell before approving
execution. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and
[docs/PROCESS.md](docs/PROCESS.md) for details.
