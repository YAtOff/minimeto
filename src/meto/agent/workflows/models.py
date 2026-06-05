"""Pydantic models for workflow manifest validation."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class OnFailurePolicy(StrEnum):
    """Failure handling strategy for a workflow step."""

    ABORT = "abort"
    CONTINUE = "continue"
    RETRY = "retry"


class SubagentConfig(BaseModel):
    """Configuration for a single subagent step in a workflow."""

    id: str = Field(pattern=r"^[a-zA-Z0-9_]+$")
    name: str
    persona: str
    systemPrompt: str
    taskInstructions: str
    injectState: dict[str, Any] = Field(default_factory=dict)
    onFailure: OnFailurePolicy = OnFailurePolicy.ABORT
    maxRetries: int = Field(default=3, ge=1, le=5)


class WorkflowManifest(BaseModel):
    """Declarative workflow manifest defining a sequential subagent pipeline."""

    model_config = ConfigDict(extra="forbid")  # pyright: ignore[reportUnannotatedClassAttribute]

    workflowId: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    goal: str
    subagents: list[SubagentConfig] = Field(min_length=1, max_length=20)


class SubagentResult(BaseModel):
    """Result from a single subagent step execution."""

    id: str
    name: str
    status: Literal["completed", "failed"]
    output: str | None = None
    error: str | None = None
    attempts: int = 1


class WorkflowResult(BaseModel):
    """Aggregate result from a complete workflow execution."""

    workflowId: str
    goal: str
    success: bool
    subagents: dict[str, SubagentResult]
    failedStep: str | None = None
