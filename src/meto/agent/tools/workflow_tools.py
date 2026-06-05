"""Workflow tool handler — executes a declarative manifest of subagent steps."""

from __future__ import annotations

import json
import logging
from typing import Any, cast

from pydantic import ValidationError

from meto.agent.context import Context
from meto.agent.shell import truncate
from meto.agent.workflows.models import WorkflowManifest
from meto.agent.workflows.runtime import WorkflowRuntime
from meto.conf import settings

logger = logging.getLogger(__name__)


def handle_run_workflow(context: Context, parameters: dict[str, Any]) -> str:
    """Handle the run_workflow tool invocation.

    Parses and validates a JSON manifest, then executes it via WorkflowRuntime.

    Args:
        context: Execution context (forked per subagent step).
        parameters: Tool parameters. Must contain "manifest" (JSON string).

    Returns:
        Concatenated step summaries or error message.
    """
    manifest_json = cast(str, parameters.get("manifest", ""))

    # Parse JSON
    try:
        manifest_data = json.loads(manifest_json)
    except json.JSONDecodeError as e:
        return f"Error: Invalid JSON in workflow manifest: {e}"

    # Validate schema
    try:
        manifest = WorkflowManifest.model_validate(manifest_data)
    except ValidationError as e:
        return f"Error: Invalid workflow manifest schema:\n{e}"

    # Execute
    runtime = WorkflowRuntime(context)
    output_parts: list[str] = []
    for chunk in runtime.run(manifest):
        output_parts.append(chunk)

    full_output = "\n".join(output_parts)
    return truncate(full_output or "(workflow produced no output)", settings.MAX_TOOL_OUTPUT_CHARS)
