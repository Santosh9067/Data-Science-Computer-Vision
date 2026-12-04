"""Focused tests for generated code, dataset metadata, reviews, and approval guards."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import nbformat

import agents.code_generator_agent as code_generator
import agents.planner_agent as planner_agent
import tools.audit_tool as audit_tool
import tools.notebook_generation_tool as notebook_generator
from agents.manager_agent import prepare_artifacts
from tools.memory_tool import search_memory, store_successful_run
from tools.eda_tool import generate_eda_script
from tools.feature_engineering_tool import generate_feature_engineering_script
from tools.execution_tool import execute_approved_script
from tools.notebook_generation_tool import _training_source, generate_training_notebook
from tools.review_tool import review_notebook, review_script


class DatasetToolTests(unittest.TestCase):
    def test_metadata_reports_shape_missing_values_and_target_candidates(self):
        try:
            from tools.dataset_tool import analyze_csv
        except ImportError as error:
            self.skipTest(f"Dataset dependency could not be imported: {error}")

        with tempfile.TemporaryDirectory() as temporary_directory:
            csv_path = Path(temporary_directory) / "sample.csv"
            csv_path.write_text(
                "feature,target\n1,yes\n2,no\n,yes\n",
                encoding="utf-8",
            )

            metadata = analyze_csv(csv_path)

        self.assertEqual(metadata["rows"], 3)
        self.assertEqual(metadata["columns_count"], 2)
        self.assertEqual(metadata["columns"][0]["missing_count"], 1)
        self.assertIn("target", metadata["candidate_target_columns"])


class GeneratedSourceTests(unittest.TestCase):
    def test_generated_scripts_are_syntactically_valid(self):
        eda_source = generate_eda_script("data.csv", "plots")
        feature_source = generate_feature_engineering_script(
            "data.csv", "features.csv", "target"
        )

        compile(eda_source, "generated_eda.py", "exec")
        compile(feature_source, "generated_features.py", "exec")

    def test_generated_notebook_training_source_is_valid_python(self):
        for problem_type in ("classification", "regression"):
            source = _training_source("data.csv", "target", problem_type)
            compile(source, "generated_training_cell.py", "exec")

    def test_notebook_generation_creates_reviewable_section_cells(self):
        import tools.notebook_generation_tool as generator

        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            csv_path = root / "sample.csv"
            csv_path.write_text("feature,target\n1,a\n2,b\n", encoding="utf-8")
            with patch.object(generator, "BASE_DIR", root):
                notebook_path = generate_training_notebook(
                    csv_path, "target", "classification"
                )
            notebook = nbformat.read(notebook_path, as_version=4)
            markdown = [
                cell.source
                for cell in notebook.cells
                if cell.cell_type == "markdown"
            ]
            for section_number in range(1, 13):
                if section_number == 8:
                    continue
                self.assertTrue(
                    any(cell.startswith(f"## {section_number}.") for cell in markdown),
                    f"Notebook is missing section {section_number}.",
                )
            self.assertIn("## 7. Model Training and 8. Model Evaluation", markdown)
            for cell in notebook.cells:
                if cell.cell_type == "code":
                    compile(cell.source, "generated_notebook_cell.py", "exec")
            review = review_notebook(notebook_path)
            self.assertTrue(review["passed"], review["errors"])


class AgentWorkflowTests(unittest.TestCase):
    def test_langgraph_prepares_and_reviews_artifacts(self):
        class FakeChatModel:
            def __init__(self, **_kwargs):
                pass

            def invoke(self, _messages):
                return SimpleNamespace(content="Inspect, review, and await approval.")

        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            csv_path = root / "sample.csv"
            csv_path.write_text("feature,target\n1,a\n2,b\n", encoding="utf-8")
            (root / "logs").mkdir()
            initial_state = {
                "dataset_path": str(csv_path),
                "dataset_metadata": {
                    "rows": 2,
                    "columns_count": 2,
                    "columns": [
                        {"name": "feature", "dtype": "int64", "missing_count": 0},
                        {"name": "target", "dtype": "object", "missing_count": 0},
                    ],
                },
                "target_column": "target",
                "problem_type": "classification",
            }
            with (
                patch.object(planner_agent, "ChatOllama", FakeChatModel),
                patch.object(code_generator, "BASE_DIR", root),
                patch.object(notebook_generator, "BASE_DIR", root),
                patch.object(audit_tool, "EVENT_LOG", root / "logs" / "workflow.jsonl"),
            ):
                result = prepare_artifacts(initial_state)

            self.assertEqual(result["current_step"], "artifacts_reviewed")
            self.assertEqual(len(result["generated_notebooks"]), 1)
            self.assertTrue(all(item["passed"] for item in result["review_results"].values()))
            self.assertTrue((root / "generated_code" / "eda.py").is_file())
            self.assertTrue((root / "generated_code" / "feature_engineering.py").is_file())


class MemoryTests(unittest.TestCase):
    def test_local_chroma_memory_can_store_and_retrieve_a_run(self):
        import tools.memory_tool as memory_tool

        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "logs").mkdir()
            with (
                patch.object(memory_tool, "BASE_DIR", root),
                patch.object(audit_tool, "EVENT_LOG", root / "logs" / "workflow.jsonl"),
            ):
                try:
                    record_id = store_successful_run(
                        {
                            "dataset_type": "tabular CSV",
                            "problem_type": "classification",
                            "best_model": "Random Forest",
                            "metrics": {"f1": 0.9},
                        }
                    )
                    matches = search_memory("classification Random Forest")
                except ImportError as error:
                    if "chromadb_rust_bindings" not in str(error):
                        raise
                    self.skipTest(f"ChromaDB native storage dependency is unavailable: {error}")

        self.assertTrue(record_id)
        self.assertTrue(matches)
        self.assertEqual(matches[0]["document"]["best_model"], "Random Forest")


class ReviewAndApprovalTests(unittest.TestCase):
    def test_reviewer_flags_unsafe_calls_without_executing_them(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            script_path = Path(temporary_directory) / "unsafe.py"
            script_path.write_text("eval('1 + 1')\n", encoding="utf-8")

            result = review_script(script_path)

        self.assertFalse(result["passed"])
        self.assertTrue(any("eval" in error for error in result["errors"]))

    def test_execution_is_denied_without_approval(self):
        with self.assertRaises(PermissionError):
            execute_approved_script("not-a-project-script.py", approved=False)


if __name__ == "__main__":
    unittest.main()
