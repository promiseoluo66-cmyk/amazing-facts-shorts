"""Regression tests for every legacy Wekoya workflow entry point."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import factcheck


class _Response:
    status = 200
    headers = {"Content-Type": "application/json"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        payload = {
            "choices": [{
                "message": {
                    "content": '[{"n":1,"verdict":"supported","note":"Matches source"}]'
                }
            }]
        }
        return json.dumps(payload).encode("utf-8")[:size]


class WekoyaApprovalPathTests(unittest.TestCase):
    def _prepare_factcheck_inputs(self, root):
        output = Path(root) / "output"
        output.mkdir()
        (output / "script.json").write_text(
            json.dumps({"narration": "Octopuses have three hearts."}),
            encoding="utf-8",
        )
        (output / "facts.txt").write_text(
            "Octopuses have three hearts. Source: https://example.com/a "
            "Additional source: https://example.com/b",
            encoding="utf-8",
        )

    def test_factcheck_blocks_before_network_without_approval(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_factcheck_inputs(root)
            previous = os.getcwd()
            try:
                os.chdir(root)
                with patch.object(factcheck, "key", "test-key"), patch.dict(
                    os.environ, {"WEKOYA_LIVE_API_APPROVED": ""}
                ), patch.object(factcheck.urllib.request, "urlopen") as request:
                    with self.assertRaisesRegex(ValueError, "explicit approval"):
                        factcheck.main()
                    request.assert_not_called()
            finally:
                os.chdir(previous)

    def test_factcheck_allows_one_mocked_request_after_approval(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_factcheck_inputs(root)
            previous = os.getcwd()
            try:
                os.chdir(root)
                with patch.object(factcheck, "key", "test-key"), patch.dict(
                    os.environ, {"WEKOYA_LIVE_API_APPROVED": "YES"}
                ), patch.object(
                    factcheck.urllib.request, "urlopen", return_value=_Response()
                ) as request:
                    factcheck.main()
                    request.assert_called_once()
            finally:
                os.chdir(previous)

    def test_minimal_probe_requires_owner_confirmation_before_curl(self):
        workflow = Path(".github/workflows/wekoya-minimal-probe.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("confirm_live_request:", workflow)
        self.assertIn("required: true", workflow)
        self.assertIn("default: false", workflow)
        self.assertIn("github.actor == github.repository_owner", workflow)
        self.assertIn("WEKOYA_LIVE_API_APPROVED", workflow)
        gate = workflow.index("require_live_api_approval")
        request = workflow.index("curl ")
        self.assertLess(gate, request)

    def test_diagnostic_workflow_requires_owner_confirmation(self):
        workflow = Path(".github/workflows/wekoya-diagnostic.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("confirm_live_request:", workflow)
        self.assertIn("required: true", workflow)
        self.assertIn("default: false", workflow)
        self.assertIn("github.actor == github.repository_owner", workflow)
        self.assertIn("WEKOYA_LIVE_API_APPROVED", workflow)


if __name__ == "__main__":
    unittest.main()
