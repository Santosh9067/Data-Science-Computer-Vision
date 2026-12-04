"""Generate a standalone, executable model-training notebook."""

import re
import shutil
from pathlib import Path
from typing import Any

import nbformat

from config import BASE_DIR


def _training_source(dataset_name: str, target: str, problem_type: str) -> str:
    return f'''from pathlib import Path
import json
import time

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingClassifier, GradientBoostingRegressor,
    RandomForestClassifier, RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, mean_absolute_error,
    mean_squared_error, precision_score, r2_score, recall_score,
    roc_auc_score, roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

DATASET_NAME = {dataset_name!r}
TARGET_COLUMN = {target!r}
PROBLEM_TYPE = {problem_type!r}

# Resolve data relative to the project when possible; the absolute fallback is recorded below.
PROJECT_ROOT = Path.cwd()
if not (PROJECT_ROOT / "datasets").exists() and (PROJECT_ROOT.parent / "datasets").exists():
    PROJECT_ROOT = PROJECT_ROOT.parent
DATA_CANDIDATES = [
    PROJECT_ROOT / "datasets" / DATASET_NAME,
    PROJECT_ROOT / DATASET_NAME,
    Path(__file__).resolve().parent / DATASET_NAME if "__file__" in globals() else PROJECT_ROOT / DATASET_NAME,
    Path({str((BASE_DIR / "datasets" / dataset_name).resolve())!r}),
]
DATA_PATH = next((path for path in DATA_CANDIDATES if path.is_file()), None)
if DATA_PATH is None:
    raise FileNotFoundError(f"Could not locate dataset {{DATASET_NAME}}. Checked: {{DATA_CANDIDATES}}")

for folder in ("models", "plots", "reports"):
    (PROJECT_ROOT / folder).mkdir(parents=True, exist_ok=True)

# 1. Dataset Loading
data = pd.read_csv(DATA_PATH, low_memory=False)
print(f"Loaded {{len(data)}} rows and {{len(data.columns)}} columns from {{DATA_PATH}}")

# 2. Dataset Summary
display(data.head())
display(data.describe(include="all").transpose())
print("Missing values by column:")
display(data.isna().sum().sort_values(ascending=False).to_frame("missing"))
if TARGET_COLUMN not in data.columns:
    raise KeyError(f"Target column {{TARGET_COLUMN!r}} was not found.")

# 3. Data Cleaning
data = data.drop_duplicates().copy()
data = data.dropna(subset=[TARGET_COLUMN])
if data.empty:
    raise ValueError("No rows remain after removing missing target values.")
if len(data) < 5:
    raise ValueError("At least five usable rows are required for a train/test split.")
if PROBLEM_TYPE == "classification" and data[TARGET_COLUMN].nunique() < 2:
    raise ValueError("Classification requires at least two target classes.")
if PROBLEM_TYPE == "regression" and not pd.api.types.is_numeric_dtype(data[TARGET_COLUMN]):
    raise TypeError("Regression requires a numeric target column.")

# 4. Feature Engineering
date_columns = [
    column for column in data.columns if column != TARGET_COLUMN
    and any(token in str(column).lower() for token in ("date", "time", "timestamp"))
]
for column in date_columns:
    parsed = pd.to_datetime(data[column], errors="coerce")
    if parsed.notna().any():
        data[f"{{column}}_year"] = parsed.dt.year
        data[f"{{column}}_month"] = parsed.dt.month
        data[f"{{column}}_day"] = parsed.dt.day
        data = data.drop(columns=[column])

X = data.drop(columns=[TARGET_COLUMN])
y = data[TARGET_COLUMN]
empty_features = X.columns[X.isna().all()].tolist()
if empty_features:
    print("Dropping entirely missing feature columns:", empty_features)
    X = X.drop(columns=empty_features)
if X.shape[1] == 0:
    raise ValueError("No usable feature columns remain.")
numeric_columns = X.select_dtypes(include="number").columns.tolist()
categorical_columns = [column for column in X.columns if column not in numeric_columns]
transformers = []
if numeric_columns:
    transformers.append(("numeric", Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ]), numeric_columns))
if categorical_columns:
    transformers.append(("categorical", Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("one_hot", OneHotEncoder(handle_unknown="ignore")),
    ]), categorical_columns))
preprocessor = ColumnTransformer(transformers, remainder="drop")

# 5. Train/Test Split
test_size = 0.25
stratify = None
if PROBLEM_TYPE == "classification":
    if y.value_counts().min() < 2:
        raise ValueError("Classification needs at least two examples of every target class.")
    test_size = max(test_size, y.nunique() / len(y))
    stratify = y
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=test_size, random_state=42, stratify=stratify
)

# 6. Model Selection Logic (transparent fixed baseline candidates)
if PROBLEM_TYPE == "classification":
    models = {{
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1),
        "Gradient Boosting": GradientBoostingClassifier(random_state=42),
    }}
    try:
        from xgboost import XGBClassifier
        if np.array_equal(np.unique(y), np.arange(y.nunique())):
            models["XGBoost"] = XGBClassifier(
                n_estimators=200, max_depth=4, learning_rate=0.05,
                eval_metric="logloss", random_state=42, n_jobs=1,
            )
        else:
            print("XGBoost skipped because class labels are not encoded as 0..n-1.")
    except ImportError:
        print("XGBoost is not installed; skipping the optional XGBoost candidate.")
    selection_metric = "f1"
else:
    models = {{
        "Linear Regression": LinearRegression(),
        "Random Forest Regressor": RandomForestRegressor(
            n_estimators=200, random_state=42, n_jobs=-1
        ),
        "Gradient Boosting Regressor": GradientBoostingRegressor(random_state=42),
    }}
    try:
        from xgboost import XGBRegressor
        models["XGBoost Regressor"] = XGBRegressor(
            n_estimators=200, max_depth=4, learning_rate=0.05,
            objective="reg:squarederror", random_state=42, n_jobs=1,
        )
    except ImportError:
        print("XGBoost is not installed; skipping the optional XGBoost candidate.")
    selection_metric = "r2"

# 7. Model Training
pipelines = {{}}
results = []
for model_name, estimator in models.items():
    pipeline = Pipeline([("preprocessor", preprocessor), ("model", estimator)])
    started = time.perf_counter()
    pipeline.fit(X_train, y_train)
    training_seconds = time.perf_counter() - started
    predictions = pipeline.predict(X_test)
    pipelines[model_name] = pipeline
    result = {{
        "model": model_name,
        "parameters": pipeline.named_steps["model"].get_params(),
        "training_seconds": round(training_seconds, 4),
    }}

    # 8. Model Evaluation
    if PROBLEM_TYPE == "classification":
        result.update({{
            "accuracy": float(accuracy_score(y_test, predictions)),
            "precision": float(precision_score(y_test, predictions, average="weighted", zero_division=0)),
            "recall": float(recall_score(y_test, predictions, average="weighted", zero_division=0)),
            "f1": float(f1_score(y_test, predictions, average="weighted", zero_division=0)),
        }})
        figure, axis = plt.subplots(figsize=(5, 4))
        axis.imshow(confusion_matrix(y_test, predictions), cmap="Blues")
        axis.set_title(f"Confusion Matrix - {{model_name}}")
        axis.set_xlabel("Predicted")
        axis.set_ylabel("Actual")
        figure.tight_layout()
        figure.savefig(PROJECT_ROOT / "plots" / f"confusion_{{model_name.lower().replace(' ', '_')}}.png")
        display(figure)
        plt.close(figure)
        if y.nunique() == 2 and hasattr(pipeline, "predict_proba"):
            probabilities = pipeline.predict_proba(X_test)[:, 1]
            try:
                result["roc_auc"] = float(roc_auc_score(y_test, probabilities))
                false_positive_rate, true_positive_rate, _ = roc_curve(y_test, probabilities, pos_label=pipeline.classes_[1])
                figure, axis = plt.subplots(figsize=(5, 4))
                axis.plot(false_positive_rate, true_positive_rate, label=f"AUC={{result['roc_auc']:.3f}}")
                axis.plot([0, 1], [0, 1], linestyle="--")
                axis.set_title(f"ROC Curve - {{model_name}}")
                axis.legend()
                figure.tight_layout()
                figure.savefig(PROJECT_ROOT / "plots" / f"roc_{{model_name.lower().replace(' ', '_')}}.png")
                display(figure)
                plt.close(figure)
            except ValueError as error:
                print("ROC curve unavailable:", error)
    else:
        result.update({{
            "r2": float(r2_score(y_test, predictions)),
            "mae": float(mean_absolute_error(y_test, predictions)),
            "rmse": float(np.sqrt(mean_squared_error(y_test, predictions))),
        }})
    results.append(result)
    print(f"{{model_name}} | parameters={{result['parameters']}} | seconds={{training_seconds:.2f}} | metrics={{ {{key: value for key, value in result.items() if key not in ('parameters', 'model')}} }}")

# 9. Feature Importance (model-native when available, otherwise permutation based)
best_metric = lambda row: row[selection_metric]
best_result = max(results, key=best_metric)
best_name = best_result["model"]
best_pipeline = pipelines[best_name]
try:
    feature_names = best_pipeline.named_steps["preprocessor"].get_feature_names_out()
    estimator = best_pipeline.named_steps["model"]
    if hasattr(estimator, "feature_importances_"):
        importances = estimator.feature_importances_
    elif hasattr(estimator, "coef_"):
        coefficients = np.asarray(estimator.coef_)
        importances = np.mean(np.abs(coefficients), axis=0) if coefficients.ndim > 1 else np.abs(coefficients)
    else:
        permutation = permutation_importance(
            best_pipeline, X_test, y_test, n_repeats=3, random_state=42, n_jobs=1
        )
        importances = permutation.importances_mean
    feature_table = pd.DataFrame({{"feature": feature_names, "importance": importances}})
    feature_table = feature_table.sort_values("importance", ascending=False).head(20)
    display(feature_table)
    axis = feature_table.sort_values("importance").plot(
        x="feature", y="importance", kind="barh", figsize=(8, 6), legend=False
    )
    axis.set_title(f"Feature Importance - {{best_name}}")
    axis.figure.tight_layout()
    axis.figure.savefig(PROJECT_ROOT / "plots" / "feature_importance.png")
    display(axis.figure)
    plt.close(axis.figure)
except (AttributeError, ValueError) as error:
    print("Feature importance unavailable:", error)

# 10. Model Comparison
comparison = pd.DataFrame(results).drop(columns=["parameters"])
display(comparison.sort_values(selection_metric, ascending=False))

# 11. Best Model Selection
joblib.dump(best_pipeline, PROJECT_ROOT / "models" / "best_model.joblib")
print(f"Selected {{best_name}} using {{selection_metric}}={{best_result[selection_metric]:.4f}}")

# 12. Final Summary
summary = {{
    "problem_type": PROBLEM_TYPE,
    "target_column": TARGET_COLUMN,
    "best_model": best_name,
    "selection_metric": selection_metric,
    "best_metrics": {{key: value for key, value in best_result.items() if key not in ("parameters", "model")}},
    "models": results,
    "features": [str(column) for column in X.columns],
    "dataset_rows": int(len(data)),
}}
results_path = PROJECT_ROOT / "reports" / "training_results.json"
results_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
print("Training results saved to:", results_path)
'''


def generate_training_notebook(
    dataset_path: str | Path, target_column: str, problem_type: str
) -> Path:
    """Write the training notebook and copy its dataset into the project data folder."""
    source_path = Path(dataset_path).resolve()
    if not source_path.is_file():
        raise FileNotFoundError("Cannot create a notebook without an existing CSV.")
    if problem_type not in {"classification", "regression"}:
        raise ValueError("Problem type must be classification or regression.")

    notebook_path = BASE_DIR / "generated_notebooks" / "model_training.ipynb"
    notebook_path.parent.mkdir(parents=True, exist_ok=True)
    (BASE_DIR / "datasets").mkdir(parents=True, exist_ok=True)
    dataset_copy = BASE_DIR / "datasets" / source_path.name
    if source_path != dataset_copy:
        shutil.copy2(source_path, dataset_copy)

    notebook: dict[str, Any] = nbformat.v4.new_notebook()
    notebook.metadata = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python"},
        "ai_data_science_agent": {
            "dataset": source_path.name,
            "target": target_column,
            "problem_type": problem_type,
        },
    }
    source = _training_source(source_path.name, target_column, problem_type)
    section_matches = list(
        re.finditer(r"(?m)^# (1|2|3|4|5|6|7|9|10|11|12)\. (.+)$", source)
    )
    cells = [
        nbformat.v4.new_markdown_cell(
            "# Transparent Model Training\n\n"
            "This notebook is standalone, uses a fixed random seed, reports every "
            "candidate model and metric, and writes the selected model and plots locally. "
            "Review all code before execution."
        ),
    ]
    preamble = source[: section_matches[0].start()].strip()
    cells.append(nbformat.v4.new_markdown_cell("## Setup and configuration"))
    cells.append(nbformat.v4.new_code_cell(preamble))
    for index, match in enumerate(section_matches):
        start = match.end()
        end = (
            section_matches[index + 1].start()
            if index + 1 < len(section_matches)
            else len(source)
        )
        section_number = match.group(1)
        title = match.group(2)
        cells.append(
            nbformat.v4.new_markdown_cell(
                f"## {section_number}. {title}"
                if section_number != "7"
                else "## 7. Model Training and 8. Model Evaluation"
            )
        )
        cells.append(nbformat.v4.new_code_cell(source[start:end].strip()))
    notebook.cells = cells
    nbformat.write(notebook, notebook_path)
    return notebook_path
