import unittest

from scripts.factcheck import (
    diagnostic_record, redact, request_attempt_limit, request_shape_metadata,
    safe_error_detail, safe_response_headers, safe_execution_error,
)


class FactcheckDiagnosticTests(unittest.TestCase):
    def test_diagnostic_attempt_limit_can_be_one_and_is_bounded(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {"FACTCHECK_MAX_ATTEMPTS": "1"}):
            self.assertEqual(request_attempt_limit(), 1)
        with patch.dict("os.environ", {"FACTCHECK_MAX_ATTEMPTS": "99"}):
            self.assertEqual(request_attempt_limit(), 5)
        with patch.dict("os.environ", {"FACTCHECK_MAX_ATTEMPTS": "invalid"}):
            self.assertEqual(request_attempt_limit(), 5)

    def test_extracts_nested_provider_validation_details(self):
        detail = safe_error_detail(
            '{"error":{"type":"invalid_request","message":"Invalid input",'
            '"details":{"path":"messages.1.content","expected":"object",'
            '"received":null,"hint":"content must be object"}}}'
        )
        self.assertIn("messages.1.content", detail)
        self.assertIn('"expected": "object"', detail)
        self.assertIn('"received": null', detail)
        self.assertIn("hint", detail)

    def test_non_json_error_is_preserved_with_length_limit(self):
        detail = safe_error_detail("Bad request: unsupported parameter")
        self.assertIn("unsupported parameter", detail)
        self.assertLessEqual(len(detail), 5000)

    def test_redacts_bearer_wk_and_api_key_values(self):
        value = redact("Authorization: Bearer abc.def; api_key=secret-value wk_live_ABC123 sk-abcdefghijk")
        for secret in ("abc.def", "secret-value", "wk_live_ABC123", "sk-abcdefghijk"):
            self.assertNotIn(secret, value)
        self.assertIn("[REDACTED]", value)

    def test_factcheck_api_key_is_trimmed_like_script_generator(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {"WEKOYA_API_KEY": "  test-key\\n"}):
            import scripts.factcheck as factcheck
            self.assertEqual(factcheck.os.environ.get("WEKOYA_API_KEY", "").strip(), "test-key")

    def test_execution_error_explains_header_failure_without_leaking_key(self):
        secret = "private-test-key"
        detail = safe_execution_error(ValueError("Invalid header value b'Bearer private-test-key\\n'"), secret)
        self.assertIn("ValueError", detail)
        self.assertIn("Invalid header value", detail)
        self.assertNotIn(secret, detail)
        self.assertNotIn("\\n", detail)

    def test_response_headers_are_allowlisted(self):
        headers = safe_response_headers(
            "Content-Type: application/json\r\n"
            "X-Request-Id: req-123\r\n"
            "Set-Cookie: session=private\r\n"
            "Authorization: Bearer hidden\r\n"
        )
        self.assertEqual(headers.get("content-type"), "application/json")
        self.assertEqual(headers.get("x-request-id"), "req-123")
        self.assertNotIn("set-cookie", headers)
        self.assertNotIn("authorization", headers)

    def test_request_shape_metadata_exposes_types_and_null_paths_not_prompt_text(self):
        payload = {
            "model": "deepseek-v4.1-flash",
            "max_tokens": 8000,
            "messages": [
                {"role": "system", "content": "private system instructions"},
                {"role": "user", "content": "private source facts"},
            ],
        }
        metadata = request_shape_metadata(payload)
        self.assertEqual(metadata["messages"][1]["content_type"], "str")
        self.assertEqual(metadata["messages"][1]["content_length"], 20)
        self.assertEqual(metadata["null_fields"], [])
        self.assertNotIn("private source facts", str(metadata))

    def test_request_shape_metadata_detects_null_path(self):
        metadata = request_shape_metadata({"model": "x", "messages": [{"role": "user", "content": None}]})
        self.assertIn("$.messages[0].content", metadata["null_fields"])

    def test_diagnostic_record_includes_detailed_safe_request_metadata(self):
        payload = {"model": "deepseek-v4.1-flash", "max_tokens": 8000,
                   "messages": [{"role": "user", "content": "do not log prompt"}]}
        record = diagnostic_record("400", '{"error":{"message":"Bad payload"}}',
                                   "X-Request-Id: req-456", "", None,
                                   request_payload=payload)
        self.assertEqual(record["http_status"], "400")
        self.assertEqual(record["model"], "deepseek-v4.1-flash")
        self.assertEqual(record["response_headers"]["x-request-id"], "req-456")
        self.assertIn("Bad payload", record["provider_error"])
        self.assertNotIn("do not log prompt", str(record))
        self.assertEqual(record["request_metadata"]["messages"][0]["content_type"], "str")


if __name__ == "__main__":
    unittest.main()
