"""Tests for workflow manifest models."""

import json

import pytest
from pydantic import ValidationError

from meto.agent.workflows.models import (
    OnFailurePolicy,
    SubagentResult,
    WorkflowManifest,
    WorkflowResult,
)

VALID_MANIFEST = {
    "workflowId": "wf_test_1",
    "goal": "Test workflow",
    "subagents": [
        {
            "id": "step_1",
            "name": "Analyzer",
            "persona": "Code Analyst",
            "systemPrompt": "Analyze code and report findings.",
            "taskInstructions": "Analyze src/app.py for issues.",
            "onFailure": "abort",
        }
    ],
}


def test_valid_manifest():
    manifest = WorkflowManifest.model_validate(VALID_MANIFEST)
    assert manifest.workflowId == "wf_test_1"
    assert len(manifest.subagents) == 1
    assert manifest.subagents[0].id == "step_1"
    assert manifest.subagents[0].onFailure == OnFailurePolicy.ABORT


def test_manifest_defaults():
    manifest = WorkflowManifest.model_validate(VALID_MANIFEST)
    step = manifest.subagents[0]
    assert step.onFailure == OnFailurePolicy.ABORT
    assert step.maxRetries == 3
    assert step.injectState == {}


def test_manifest_multi_step():
    data = {
        "workflowId": "wf_multi",
        "goal": "Multi-step workflow",
        "subagents": [
            {
                "id": "scanner",
                "name": "Scanner",
                "persona": "Auditor",
                "systemPrompt": "Scan code.",
                "taskInstructions": "Scan all files.",
                "onFailure": "abort",
            },
            {
                "id": "fixer",
                "name": "Fixer",
                "persona": "Coder",
                "systemPrompt": "Fix code.",
                "taskInstructions": "Fix issues found by {{subagents.scanner.output}}",
                "onFailure": "retry",
                "maxRetries": 5,
            },
        ],
    }
    manifest = WorkflowManifest.model_validate(data)
    assert len(manifest.subagents) == 2
    assert manifest.subagents[1].maxRetries == 5
    assert manifest.subagents[1].onFailure == OnFailurePolicy.RETRY


def test_manifest_rejects_unknown_fields():
    data = {**VALID_MANIFEST, "unknownField": "value"}
    with pytest.raises(ValidationError):
        WorkflowManifest.model_validate(data)


def test_manifest_rejects_empty_subagents():
    data = {**VALID_MANIFEST, "subagents": []}
    with pytest.raises(ValidationError):
        WorkflowManifest.model_validate(data)


def test_manifest_rejects_invalid_id():
    data = {
        "workflowId": "wf_bad",
        "goal": "Bad id",
        "subagents": [
            {
                "id": "has-dashes-and.dots",
                "name": "Bad",
                "persona": "Test",
                "systemPrompt": "Test",
                "taskInstructions": "Test",
            },
        ],
    }
    with pytest.raises(ValidationError):
        WorkflowManifest.model_validate(data)


def test_manifest_rejects_invalid_workflow_id():
    data = {**VALID_MANIFEST, "workflowId": "has spaces"}
    with pytest.raises(ValidationError):
        WorkflowManifest.model_validate(data)


def test_manifest_rejects_too_many_steps():
    steps = [
        {
            "id": f"step_{i}",
            "name": f"Step {i}",
            "persona": "Test",
            "systemPrompt": "Test",
            "taskInstructions": "Test",
        }
        for i in range(21)
    ]
    data = {"workflowId": "wf_big", "goal": "Too many", "subagents": steps}
    with pytest.raises(ValidationError):
        WorkflowManifest.model_validate(data)


def test_manifest_max_retries_bounds():
    data = {
        **VALID_MANIFEST,
        "subagents": [{**VALID_MANIFEST["subagents"][0], "maxRetries": 0}],
    }
    with pytest.raises(ValidationError):
        WorkflowManifest.model_validate(data)

    data2 = {
        **VALID_MANIFEST,
        "subagents": [{**VALID_MANIFEST["subagents"][0], "maxRetries": 6}],
    }
    with pytest.raises(ValidationError):
        WorkflowManifest.model_validate(data2)


def test_subagent_result_completed():
    result = SubagentResult(id="s1", name="Step 1", status="completed", output="done", attempts=1)
    assert result.status == "completed"
    assert result.output == "done"


def test_subagent_result_failed():
    result = SubagentResult(id="s1", name="Step 1", status="failed", error="boom", attempts=2)
    assert result.status == "failed"
    assert result.error == "boom"


def test_workflow_result():
    result = WorkflowResult(
        workflowId="wf_1",
        goal="Test",
        success=True,
        subagents={"s1": SubagentResult(id="s1", name="S1", status="completed", output="ok")},
        failedStep=None,
    )
    assert result.success
    assert result.failedStep is None


def test_manifest_from_json_string():
    """Verify manifest can be parsed from JSON string (as LLM would provide)."""
    json_str = json.dumps(VALID_MANIFEST)
    parsed = json.loads(json_str)
    manifest = WorkflowManifest.model_validate(parsed)
    assert manifest.workflowId == "wf_test_1"
