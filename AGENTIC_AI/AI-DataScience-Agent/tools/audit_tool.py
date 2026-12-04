"""Append-only event logging for state changes and tool executions."""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from config import BASE_DIR

EVENT_LOG = BASE_DIR / "logs" / "workflow.jsonl"


def log_event(event: str, details: Mapping[str, Any]) -> None:
    """Write an event to both the application log and an append-only JSONL audit log."""
    EVENT_LOG.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "details": dict(details),
    }
    with EVENT_LOG.open("a", encoding="utf-8") as audit_file:
        audit_file.write(json.dumps(record, default=str) + "\n")
    logging.getLogger("ai_data_science_agent").info(
        "%s %s", event, json.dumps(details, default=str)
    )


def log_state_update(node_name: str, updates: Mapping[str, Any]) -> None:
    """Record each changed field without copying dataset examples into audit logs."""
    log_event(
        "state_update",
        {
            "node": node_name,
            "fields": sorted(updates),
            "current_step": updates.get("current_step"),
            "status": updates.get("status"),
        },
    )


def log_tool_result(tool_name: str, details: Mapping[str, Any]) -> None:
    """Record a tool's outcome without hiding failures or output paths."""
    log_event("tool_result", {"tool": tool_name, **dict(details)})
