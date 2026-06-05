"""Tests for workflow state interpolation engine."""

from meto.agent.workflows.models import SubagentResult
from meto.agent.workflows.state import WorkflowState


def test_interpolate_single_reference():
    state = WorkflowState()
    state.record_result(
        SubagentResult(id="scanner", name="Scanner", status="completed", output="3 issues found")
    )

    result = state.interpolate("Results: {{subagents.scanner.output}}")
    assert result == "Results: 3 issues found"


def test_interpolate_multiple_references():
    state = WorkflowState()
    state.record_result(SubagentResult(id="a", name="A", status="completed", output="output_a"))
    state.record_result(SubagentResult(id="b", name="B", status="completed", output="output_b"))

    template = "A={{subagents.a.output}} and B={{subagents.b.output}}"
    assert state.interpolate(template) == "A=output_a and B=output_b"


def test_interpolate_same_reference_twice():
    state = WorkflowState()
    state.record_result(
        SubagentResult(id="scanner", name="Scanner", status="completed", output="found 5")
    )

    result = state.interpolate("{{subagents.scanner.output}} then {{subagents.scanner.output}}")
    assert result == "found 5 then found 5"


def test_interpolate_missing_subagent():
    state = WorkflowState()
    result = state.interpolate("{{subagents.missing.output}}")
    assert result == "[No output available from subagent 'missing']"


def test_interpolate_failed_subagent():
    state = WorkflowState()
    state.record_result(SubagentResult(id="bad", name="Bad", status="failed", error="crash"))

    result = state.interpolate("{{subagents.bad.output}}")
    assert result == "[No output available from subagent 'bad']"


def test_interpolate_no_templates():
    state = WorkflowState()
    assert state.interpolate("plain text") == "plain text"


def test_interpolate_empty_output():
    state = WorkflowState()
    state.record_result(SubagentResult(id="empty", name="Empty", status="completed", output=""))

    result = state.interpolate("{{subagents.empty.output}}")
    assert result == ""


def test_results_summary():
    state = WorkflowState()
    state.record_result(SubagentResult(id="a", name="A", status="completed", output="ok"))
    state.record_result(SubagentResult(id="b", name="B", status="failed", error="err"))

    summary = state.results_summary()
    assert summary == {"a": "completed", "b": "failed"}


def test_results_summary_empty():
    state = WorkflowState()
    assert state.results_summary() == {}
