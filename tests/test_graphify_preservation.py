"""Offline regression checks for the repository's existing Graphify setup."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
GRAPHIFY_WORKFLOW = WORKFLOWS / "graphify.yml"
GRAPHIFY_DOCS = ROOT / "docs" / "GRAPHIFY.md"


class GraphifyPreservationTests(unittest.TestCase):
    def test_exactly_one_graphify_workflow_exists(self):
        matches = sorted(
            path.relative_to(ROOT).as_posix()
            for path in WORKFLOWS.glob("*graphify*")
            if path.is_file()
        )
        self.assertEqual(matches, [".github/workflows/graphify.yml"])

    def test_graphify_workflow_keeps_manual_weekly_and_change_triggers(self):
        content = GRAPHIFY_WORKFLOW.read_text(encoding="utf-8")
        for required in (
            "workflow_dispatch:",
            'cron: "17 3 * * 1"',
            "push:",
            "pull_request:",
            "branches: [main]",
        ):
            with self.subTest(required=required):
                self.assertIn(required, content)

    def test_graphify_remains_code_only_and_read_only(self):
        content = GRAPHIFY_WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("contents: read", content)
        self.assertIn("GRAPHIFY_BACKEND: none", content)
        self.assertIn("graphify extract . --code-only --out .", content)
        self.assertNotIn("OPENAI_API_KEY", content)
        self.assertNotIn("WEKOYA_API_KEY", content)

    def test_graphify_output_is_validated_and_uploaded_as_artifact(self):
        content = GRAPHIFY_WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("test -s graphify-out/graph.json", content)
        self.assertIn("actions/upload-artifact@v4", content)
        self.assertIn("path: graphify-out/", content)
        self.assertIn("retention-days: 14", content)

    def test_documentation_explains_artifact_retrieval(self):
        content = GRAPHIFY_DOCS.read_text(encoding="utf-8")
        self.assertIn("Actions", content)
        self.assertIn("amazing-facts-graphify-", content)
        self.assertIn("not committed to the source tree", content)


if __name__ == "__main__":
    unittest.main()
