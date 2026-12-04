# Project status

## Completed features

- Streamlit CSV upload, size checks, local storage, and dataset metadata.
- Explicit target-column and classification/regression selection.
- LangGraph planner, code-generation, and review sequence.
- Ollama planning through the configured chat model.
- Deterministic generated EDA and feature-engineering Python scripts.
- Standalone Jupyter notebook generation for classification and regression.
- Static syntax and basic unsafe-operation review for scripts and notebook cells.
- UI source inspection, editing, re-review, approval, rejection, and execution gates.
- Separate approved script and notebook execution with timeout and captured logs.
- Model comparison, selected-model persistence, plots, and JSON metrics.
- Final Markdown report and local ChromaDB run memory/search.
- Typed workflow state, environment-backed settings, logging, and beginner docs.

## Remaining work / optional enhancements

- Add a real operating-system or container sandbox for approved Python execution.
- Add cancellation/progress reporting for long-running notebook cells.
- Add richer target inference and user-configurable validation strategies.
- Add a dedicated automated test suite for each supported sklearn version.
- Add exportable run bundles and optional dataset/model cleanup controls.

## Known limitations

- Static review is heuristic and is not a security boundary.
- Approved code runs with the current user's operating-system permissions.
- The planner requires a running Ollama server and configured local model.
- ChromaDB retrieval uses deterministic token hashing, not a semantic embedding model.
- ChromaDB's native storage library must load successfully on the user's Windows/Python
  installation; otherwise memory storage is reported as unavailable.
- Large or high-cardinality datasets may require more memory/time than the local machine
  has available; the notebook uses baseline models and a configurable timeout.
- XGBoost is optional and is skipped when it is not installed.
- The current workflow stores state in Streamlit's session state; it does not provide
  multi-user authentication or durable per-user session recovery.
- The app supports CSV input; other file formats are not implemented.

## Future enhancements

- Add sandboxed execution with explicit filesystem and network allowlists.
- Add saved, resumable workflow state and multi-user access controls.
- Add richer experiment tracking and user-selected model parameters.
- Add feature-engineering suggestions with explicit provenance and reversible steps.
- Add additional model diagnostics and configurable validation methodology.
