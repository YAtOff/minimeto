"""Workflow state management and template interpolation."""

from __future__ import annotations

import re

from meto.agent.workflows.models import SubagentResult

# Matches {{subagents.<id>.output}} where id is alphanumeric+underscore
_TEMPLATE_RE = re.compile(r"\{\{subagents\.([a-zA-Z0-9_]+)\.output\}\}")


class WorkflowState:
    """Accumulates outputs from completed subagent steps and interpolates them into templates."""

    def __init__(self) -> None:
        self._results: dict[str, SubagentResult] = {}

    def record_result(self, result: SubagentResult) -> None:
        """Store the result of a completed subagent step."""
        self._results[result.id] = result

    def get_output(self, agent_id: str) -> str | None:
        """Return the output of a completed subagent, or None if not available."""
        result = self._results.get(agent_id)
        return result.output if result and result.status == "completed" else None

    def interpolate(self, template: str) -> str:
        """Replace {{subagents.<id>.output}} tokens with recorded outputs."""

        def _replacer(match: re.Match[str]) -> str:
            agent_id = match.group(1)
            output = self.get_output(agent_id)
            if output is not None:
                return output
            return f"[No output available from subagent '{agent_id}']"

        return _TEMPLATE_RE.sub(_replacer, template)

    def results_summary(self) -> dict[str, str]:
        """Return {id: status} for all recorded results."""
        return {rid: r.status for rid, r in self._results.items()}
