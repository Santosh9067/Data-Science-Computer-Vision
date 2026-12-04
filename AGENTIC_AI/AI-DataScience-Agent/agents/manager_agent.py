"""Coordinate planning, artifact generation, and review with a LangGraph state graph."""

from typing import Any

from langgraph.graph import END, START, StateGraph

from agents.code_generator_agent import generate_artifacts
from agents.planner_agent import create_plan
from agents.reviewer_agent import review_artifacts
from state.state_schema import AssistantState
from tools.audit_tool import log_state_update


def _logged_node(node_name: str, action: Any) -> Any:
    """Wrap a node so every partial state update is recorded in the local audit log."""
    def run(state: AssistantState) -> dict[str, Any]:
        updates = action(state)
        log_state_update(node_name, updates)
        return updates

    return run


def build_preparation_graph() -> Any:
    """Build the visible prepare-only graph; approval and execution stay in the UI."""
    graph = StateGraph(AssistantState)
    graph.add_node("planner", _logged_node("planner", create_plan))
    graph.add_node("code_generator", _logged_node("code_generator", generate_artifacts))
    graph.add_node("reviewer", _logged_node("reviewer", review_artifacts))
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "code_generator")
    graph.add_edge("code_generator", "reviewer")
    graph.add_edge("reviewer", END)
    return graph.compile()


def prepare_artifacts(initial_state: dict[str, Any]) -> dict[str, Any]:
    """Run the preparation graph and return its complete resulting state."""
    return build_preparation_graph().invoke(initial_state)