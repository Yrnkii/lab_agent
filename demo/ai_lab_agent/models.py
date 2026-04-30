from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class WorkItem:
    id: str
    title: str
    owner: str
    status: str = "pending"
    evidence: str = ""
    output: str = ""


@dataclass
class ExperimentSpec:
    title: str
    experiment_type: str
    preferred_language: str
    objectives: list[str] = field(default_factory=list)
    environment: list[str] = field(default_factory=list)
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    grading_points: list[str] = field(default_factory=list)
    tasks: list[WorkItem] = field(default_factory=list)
    source_path: str = ""


@dataclass
class GeneratedArtifact:
    path: str
    description: str


@dataclass
class ValidationResult:
    ok: bool
    issues: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    stdout: str = ""
    stderr: str = ""


@dataclass
class WorkflowResult:
    spec: ExperimentSpec
    artifacts: list[GeneratedArtifact]
    validation: ValidationResult
    output_dir: str


def to_plain_data(value: Any) -> Any:
    if hasattr(value, "__dataclass_fields__"):
        return asdict(value)
    if isinstance(value, Path):
        return str(value)
    return value
