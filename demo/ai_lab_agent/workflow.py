from __future__ import annotations

from pathlib import Path

from .agents import AnalysisWritingAgent, CodeGenerationAgent, RunValidationAgent, TaskParsingAgent
from .document_loader import load_guide
from .models import WorkflowResult


class LabAgentWorkflow:
    """Coordinates the four-agent closed loop from guide to deliverables."""

    def __init__(self) -> None:
        self.parser = TaskParsingAgent()
        self.codegen = CodeGenerationAgent()
        self.validator = RunValidationAgent()
        self.writer = AnalysisWritingAgent()

    def run(self, guide_path: str | Path, output_dir: str | Path, language: str | None = None) -> WorkflowResult:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        text = load_guide(guide_path)
        spec = self.parser.parse(text, source_path=str(guide_path), language=language)
        artifacts = self.codegen.generate(spec, out)
        validation = self.validator.validate(spec, out)
        artifacts.extend(self.writer.write(spec, validation, out))
        return WorkflowResult(spec=spec, artifacts=artifacts, validation=validation, output_dir=str(out))
