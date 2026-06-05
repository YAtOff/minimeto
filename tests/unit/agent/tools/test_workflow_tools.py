"""Tests for the run_workflow tool handler."""

import json
from unittest.mock import MagicMock, patch

import pytest

from meto.agent.context import Context
from meto.agent.tools.workflow_tools import handle_run_workflow
from meto.agent.workflows.models import WorkflowManifest

VALID_MANIFEST = {
    "workflowId": "wf_test",
    "goal": "Test workflow",
    "subagents": [
        {
            "id": "step_1",
            "name": "Analyzer",
            "persona": "Code Analyst",
            "systemPrompt": "Analyze code.",
            "taskInstructions": "Analyze src/app.py.",
            "onFailure": "abort",
        }
    ],
}


@pytest.fixture
def mock_context():
    ctx = MagicMock(spec=Context)
    ctx.fork.return_value = MagicMock(spec=Context)
    return ctx


def test_handle_run_workflow_invalid_json(mock_context):
    result = handle_run_workflow(mock_context, {"manifest": "not json{{{"})
    assert "Error: Invalid JSON" in result


def test_handle_run_workflow_invalid_schema(mock_context):
    bad_manifest = {"workflowId": "wf_test"}  # missing goal and subagents
    result = handle_run_workflow(mock_context, {"manifest": json.dumps(bad_manifest)})
    assert "Error: Invalid workflow manifest schema" in result


def test_handle_run_workflow_missing_manifest(mock_context):
    result = handle_run_workflow(mock_context, {})
    assert "Error" in result  # empty string fails JSON parse


def test_handle_run_workflow_success(mock_context):
    with patch("meto.agent.tools.workflow_tools.WorkflowRuntime") as MockRuntime:
        mock_instance = MagicMock()
        mock_instance.run.return_value = iter(["✅ Step 'Analyzer' (step_1): completed"])
        MockRuntime.return_value = mock_instance

        result = handle_run_workflow(mock_context, {"manifest": json.dumps(VALID_MANIFEST)})
        assert "completed" in result
        MockRuntime.assert_called_once_with(mock_context)
        mock_instance.run.assert_called_once()

        # Verify manifest was validated
        call_args = mock_instance.run.call_args
        manifest = call_args[0][0]
        assert isinstance(manifest, WorkflowManifest)
        assert manifest.workflowId == "wf_test"


def test_handle_run_workflow_abort_on_failure(mock_context):
    manifest_data = {
        "workflowId": "wf_abort",
        "goal": "Abort test",
        "subagents": [
            {
                "id": "fail_step",
                "name": "Failing Step",
                "persona": "Tester",
                "systemPrompt": "Fail immediately.",
                "taskInstructions": "Do something that fails.",
                "onFailure": "abort",
            },
            {
                "id": "never_reached",
                "name": "Should Not Run",
                "persona": "Tester",
                "systemPrompt": "Should not be reached.",
                "taskInstructions": "This should never execute.",
                "onFailure": "abort",
            },
        ],
    }

    with patch("meto.agent.tools.workflow_tools.WorkflowRuntime") as MockRuntime:
        mock_instance = MagicMock()
        mock_instance.run.return_value = iter(
            [
                "❌ Step 'Failing Step' (fail_step): failed",
                "🛑 Workflow 'Abort test' aborted",
            ]
        )
        MockRuntime.return_value = mock_instance

        result = handle_run_workflow(mock_context, {"manifest": json.dumps(manifest_data)})
        assert "aborted" in result
