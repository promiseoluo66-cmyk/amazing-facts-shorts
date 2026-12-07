import unittest

from scripts.factcheck import diagnostic_record, redact, request_attempt_limit, safe_error_detail, safe_response_headers


class FactcheckDiagnosticTests(unittest.TestCase):
    def test_diagnostic_attempt_limit_can_be_one_and_is_bounded(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {"FACTCHECK_MAX_ATTEMPTS": "1"}):
            self.assertEqual(request_attempt_limit(), 1)
        with patch.dict("os.environ", {"FACTCHECK_MAX_ATTEMPTS": "99"}):
            self.assertEqual(request_attempt_limit(), 5)
        with patch.dict("os.environ", {"FACTCHECK_MAX_ATTEMPTS": "invalid"}):
            self.assertEqual(request_attempt_limit(), 5)

    def test_extracts_provider_json_error_without_full_body(self):
        detail = safe_error_detail('{"error":{"type":"invalid_request_error","code":"model_not_found","message":"Unknown model"}}')
        self.assertIn("model_not_found", detail)
        self.assertIn("Unknown model", detail)

    def test_non_json_error_is_preserved_with_length_limit(self):
        detail = safe_error_detail("Bad request: unsupported parameter")
        self.assertIn("unsupported parameter", detail)
        self.assertLessEqual(len(detail), 1200)

    def test_redacts_bearer_and_api_key_values(self):
        value = redact("Authorization: Bearer abc.def; api_key=secret-value sk-abcdefghijk")
        self.assertNotIn("abc.def", value)
        self.assertNotIn("secret-value", value)
        self.assertNotIn("sk-abcdefghijk", value)
        self.assertIn("[REDACTED]", value)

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

    def test_diagnostic_record_includes_safe_request_metadata(self):
        record = diagnostic_record("400", '{"error":{"message":"Bad payload"}}',
                                   "X-Request-Id: req-456", "", None)
        self.assertEqual(record["http_status"], "400")
        self.assertEqual(record["model"], "deepseek-v4.1-flash")
        self.assertEqual(record["response_headers"]["x-request-id"], "req-456")
        self.assertIn("Bad payload", record["provider_error"])


if __name__ == "__main__":
    unittest.main()
