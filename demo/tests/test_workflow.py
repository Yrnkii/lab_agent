from pathlib import Path
import tempfile
import unittest

from ai_lab_agent.workflow import LabAgentWorkflow


class WorkflowSmokeTest(unittest.TestCase):
    def test_python_workflow_generates_report_and_metrics(self) -> None:
        root = Path(__file__).resolve().parents[1]
        guide = root / "sample_guides" / "ml_linear_regression.md"
        with tempfile.TemporaryDirectory() as tmp:
            result = LabAgentWorkflow().run(guide, tmp, "python")
            self.assertTrue((Path(tmp) / "report_draft.md").exists())
            self.assertTrue((Path(tmp) / "results" / "metrics.json").exists())
            self.assertEqual(result.spec.preferred_language, "python")
            self.assertFalse(result.validation.issues)


if __name__ == "__main__":
    unittest.main()
