"""Workflow runtime engine — executes a manifest as a sequential subagent pipeline."""

from __future__ import annotations

import logging
from collections.abc import Generator

from rich.console import Console
from rich.panel import Panel

from meto.agent.agent import Agent
from meto.agent.context import Context
from meto.agent.exceptions import AgentInterrupted, MaxStepsExceededError
from meto.agent.shell import truncate
from meto.agent.workflows.models import (
    OnFailurePolicy,
    SubagentConfig,
    SubagentResult,
    WorkflowManifest,
)
from meto.agent.workflows.state import WorkflowState
from meto.conf import settings

logger = logging.getLogger(__name__)

# Default tools for workflow subagents (full code-editing capability)
_DEFAULT_WORKFLOW_TOOLS: list[str] = [
    "read_file",
    "write_file",
    "replace_text_in_file",
    "insert_in_file",
    "grep_search",
    "list_dir",
    "shell",
    "fetch",
]


class WorkflowRuntime:
    """Sequential workflow executor.

    Executes a WorkflowManifest by spawning an ad-hoc Agent for each
    subagent step, interpolating state from prior steps, and collecting
    results.
    """

    def __init__(self, context: Context) -> None:
        self._context: Context = context
        self._state: WorkflowState = WorkflowState()
        self._console: Console = Console()

    def run(self, manifest: WorkflowManifest) -> Generator[str, None, None]:
        """Execute the manifest sequentially, yielding step summaries."""

        total = len(manifest.subagents)
        self._display_start(manifest, total)

        for i, config in enumerate(manifest.subagents):
            step_num = i + 1
            self._display_step_start(config, step_num, total)

            # Execute step (with retry if configured)
            result = self._execute_step(config)

            self._state.record_result(result)
            self._display_step_end(result, step_num, total)

            # Yield summary for the main conversation
            yield self._format_step_output(result)

            # Handle failure
            if result.status == "failed" and config.onFailure == OnFailurePolicy.ABORT:
                yield self._format_abort(manifest, result)
                return

        self._display_complete(manifest, total)

    def _execute_step(self, config: SubagentConfig) -> SubagentResult:
        """Execute a single subagent step, retrying on failure if configured."""
        from meto.agent.agent_loop import run_agent_loop  # noqa: F811

        max_attempts = config.maxRetries if config.onFailure == OnFailurePolicy.RETRY else 1

        for attempt in range(1, max_attempts + 1):
            try:
                instructions = self._state.interpolate(config.taskInstructions)
                prompt = self._build_prompt(config, instructions)

                agent = Agent.adhoc(
                    name=config.id,
                    prompt=f"Your persona: {config.persona}\n\n{config.systemPrompt}",
                    allowed_tools=_DEFAULT_WORKFLOW_TOOLS,
                )

                forked = self._context.fork()

                output_parts: list[str] = []
                for chunk in run_agent_loop(agent, prompt, forked):
                    output_parts.append(chunk)

                raw_output = "\n".join(output_parts)
                output = truncate(raw_output or "(no output)", settings.MAX_TOOL_OUTPUT_CHARS)

                return SubagentResult(
                    id=config.id,
                    name=config.name,
                    status="completed",
                    output=output,
                    attempts=attempt,
                )

            except AgentInterrupted:
                return SubagentResult(
                    id=config.id,
                    name=config.name,
                    status="failed",
                    error="Interrupted by user",
                    attempts=attempt,
                )
            except MaxStepsExceededError as e:
                if attempt < max_attempts:
                    logger.info(
                        "Retrying step '%s' (attempt %d/%d)", config.id, attempt + 1, max_attempts
                    )
                    continue
                return SubagentResult(
                    id=config.id,
                    name=config.name,
                    status="failed",
                    error=str(e),
                    attempts=attempt,
                )
            except Exception as e:
                if attempt < max_attempts:
                    logger.info(
                        "Retrying step '%s' after error (attempt %d/%d)",
                        config.id,
                        attempt + 1,
                        max_attempts,
                    )
                    continue
                logger.error("Workflow step '%s' failed: %s", config.id, e, exc_info=True)
                return SubagentResult(
                    id=config.id,
                    name=config.name,
                    status="failed",
                    error=f"{type(e).__name__}: {e}",
                    attempts=attempt,
                )

        # Exhausted retries
        return SubagentResult(
            id=config.id,
            name=config.name,
            status="failed",
            error="Exhausted retries",
            attempts=max_attempts,
        )

    def _build_prompt(self, config: SubagentConfig, instructions: str) -> str:
        """Build the full prompt for a subagent step."""
        parts = [f"## Task\n{instructions}"]
        if config.injectState:
            import json

            parts.append(f"## Additional Context\n{json.dumps(config.injectState, indent=2)}")
        return "\n\n".join(parts)

    def _format_step_output(self, result: SubagentResult) -> str:
        """Format a step result as a text summary for the main conversation."""
        status_icon = "✅" if result.status == "completed" else "❌"
        lines = [f"{status_icon} Step '{result.name}' ({result.id}): {result.status}"]
        if result.attempts > 1:
            lines.append(f"   Attempts: {result.attempts}")
        if result.output and result.status == "completed":
            # Include truncated output
            preview = result.output[:2000]
            if len(result.output) > 2000:
                preview += "..."
            lines.append(f"   Output:\n{preview}")
        if result.error:
            lines.append(f"   Error: {result.error}")
        return "\n".join(lines)

    def _format_abort(self, manifest: WorkflowManifest, failed: SubagentResult) -> str:
        """Format an abort message when the pipeline is stopped."""
        return (
            f"\n🛑 Workflow '{manifest.goal}' aborted at step '{failed.name}' ({failed.id})."
            f"\n   Error: {failed.error}"
        )

    # --- Rich display methods ---

    def _display_start(self, manifest: WorkflowManifest, total: int) -> None:
        self._console.print()
        self._console.print(
            Panel(
                f"[bold]{manifest.goal}[/bold]\n[dim]{total} step(s) · {manifest.workflowId}[/dim]",
                title="🔄 Starting Workflow",
                border_style="blue",
                padding=(0, 1),
            )
        )

    def _display_step_start(self, config: SubagentConfig, step: int, total: int) -> None:
        self._console.print(
            Panel(
                f"[bold cyan]{config.name}[/bold cyan]\n[dim]{config.persona}[/dim]",
                title=f"[dim]⚡ Step {step}/{total}[/dim]",
                border_style="magenta",
                padding=(0, 1),
            )
        )

    def _display_step_end(self, result: SubagentResult, step: int, total: int) -> None:
        icon = "✅" if result.status == "completed" else "❌"
        color = "green" if result.status == "completed" else "red"
        suffix = f" (attempt {result.attempts})" if result.attempts > 1 else ""
        self._console.print(
            Panel(
                f"[{color}]{icon} {result.status}{suffix}[/{color}]",
                title=f"[dim]Step {step}/{total} done[/dim]",
                border_style="magenta",
                padding=(0, 1),
            )
        )

    def _display_complete(self, manifest: WorkflowManifest, total: int) -> None:
        summary = self._state.results_summary()
        completed = sum(1 for s in summary.values() if s == "completed")
        self._console.print(
            Panel(
                f"[bold green]✨ Workflow complete[/bold green]\n"
                f"[dim]{completed}/{total} steps succeeded · {manifest.workflowId}[/dim]",
                border_style="blue",
                padding=(0, 1),
            )
        )
        self._console.print()
