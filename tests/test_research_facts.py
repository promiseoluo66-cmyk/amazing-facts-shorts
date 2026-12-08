import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError
from urllib.request import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import research_facts


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return json.dumps(self.payload).encode("utf-8")


class ResearchFactsTests(unittest.TestCase):
    def test_search_parses_results_and_deduplicates_urls(self):
        payload = {"results": [
            {"url": "https://example.org/a", "content": "Fact A"},
            {"url": "https://example.org/a", "content": "Duplicate"},
            {"url": "https://example.org/b", "content": "Fact B"},
            {"url": "javascript:alert(1)", "content": "Bad URL"},
            {"url": "https://example.org/c", "content": "   "},
            "not-an-object",
        ]}
        with patch.object(research_facts.urllib.request, "urlopen",
                          return_value=FakeResponse(payload)) as mocked:
            results = research_facts.search("octopus", "dummy-key", ["nasa.gov"])
        self.assertEqual(results, [
            ("https://example.org/a", "Fact A"),
            ("https://example.org/b", "Fact B"),
        ])
        request = mocked.call_args.args[0]
        self.assertIsInstance(request, Request)
        self.assertEqual(json.loads(request.data)["include_domains"], ["nasa.gov"])
        self.assertNotIn("dummy-key", request.data.decode("utf-8"))

    def test_search_rejects_network_failure_without_leaking_details(self):
        with patch.object(research_facts.urllib.request, "urlopen",
                          side_effect=URLError("private transport detail")):
            with self.assertRaisesRegex(RuntimeError, "network error") as caught:
                research_facts.search("topic", "secret")
        self.assertNotIn("private transport detail", str(caught.exception))
        self.assertNotIn("secret", str(caught.exception))

    def test_main_falls_back_to_broad_search_and_writes_sources(self):
        first = [("https://trusted.example/one", "A" * 90)]
        second = [
            ("https://source.example/two", "B" * 140),
            ("https://source.example/three", "C" * 140),
        ]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "TOPIC": "octopus hearts", "TAVILY_API_KEY": "test-secret"
        }), patch.object(research_facts, "search", side_effect=[first, second]) as mocked:
            previous = os.getcwd()
            try:
                os.chdir(tmp)
                research_facts.main()
                output = Path("output/facts.txt").read_text(encoding="utf-8")
            finally:
                os.chdir(previous)
        self.assertEqual(mocked.call_count, 2)
        self.assertIn("https://source.example/two", output)
        self.assertIn("https://source.example/three", output)
        self.assertGreaterEqual(len(output.strip()), 300)

    def test_main_rejects_missing_topic_before_search(self):
        with patch.dict(os.environ, {"TOPIC": "", "TAVILY_API_KEY": "test-secret"}), \
             patch.object(research_facts, "search") as mocked:
            with self.assertRaisesRegex(RuntimeError, "TOPIC input is empty"):
                research_facts.main()
        mocked.assert_not_called()

    def test_main_rejects_missing_key_before_search(self):
        with patch.dict(os.environ, {"TOPIC": "octopus", "TAVILY_API_KEY": ""}), \
             patch.object(research_facts, "search") as mocked:
            with self.assertRaisesRegex(RuntimeError, "secret is missing"):
                research_facts.main()
        mocked.assert_not_called()

    def test_main_rejects_too_few_sources(self):
        with patch.dict(os.environ, {"TOPIC": "octopus", "TAVILY_API_KEY": "test-secret"}), \
             patch.object(research_facts, "search", return_value=[
                 ("https://one.example", "Only one source")
             ]):
            with self.assertRaisesRegex(RuntimeError, "fewer than two"):
                research_facts.main()


class ScriptWorkflowSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = (Path(__file__).resolve().parents[1] /
                        ".github/workflows/script-generator.yml").read_text(encoding="utf-8")

    def test_blank_facts_triggers_automatic_research(self):
        self.assertIn("github.event.inputs.facts == ''", self.workflow)
        self.assertIn("python3 scripts/research_facts.py", self.workflow)

    def test_research_and_validation_precede_deepseek(self):
        research = self.workflow.index("python3 scripts/research_facts.py")
        validation = self.workflow.index("Prepare source facts for script generation")
        generation = self.workflow.index("Generate script with DeepSeek")
        self.assertLess(research, validation)
        self.assertLess(validation, generation)
        self.assertIn("FACTS_B64", self.workflow)
        self.assertIn("base64 -d", self.workflow)

    def test_video_rendering_remains_explicitly_gated(self):
        self.assertIn("default: false", self.workflow)
        self.assertIn("github.event.inputs.continue_to_video == 'true'", self.workflow)

    def test_script_only_workflow_does_not_add_telegram_or_upload_steps(self):
        self.assertNotRegex(self.workflow.lower(), r"- name:[^\\n]*telegram")
        self.assertNotIn("youtube.upload", self.workflow.lower())
        self.assertNotIn("Inkling", self.workflow)
        self.assertNotIn("Gonka", self.workflow)


if __name__ == "__main__":
    unittest.main()
