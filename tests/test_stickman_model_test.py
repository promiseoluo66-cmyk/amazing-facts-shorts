"""Offline tests for the one-shot GonkaRouter diagnostic client."""
import io
import json
import socket
import unittest
import urllib.error
from unittest.mock import patch

from scripts.stickman import model_test


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload = payload
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return self.payload[:size]


def provider_payload(content='{"ok":true}', usage=None):
    data = {
        "choices": [{"message": {"content": content}}],
    }
    if usage is not None:
        data["usage"] = usage
    return json.dumps(data).encode("utf-8")


class StickmanModelTestTests(unittest.TestCase):
    def test_api_url_uses_direct_gonkarouter_endpoint_without_supabase(self):
        self.assertEqual(
            model_test.API_URL,
            "https://api.gonkarouter.io/v1/chat/completions",
        )
        self.assertNotIn("supabase", model_test.API_URL.lower())

    def test_candidate_allow_list_contains_only_remaining_models(self):
        self.assertEqual(len(model_test.CANDIDATE_MODELS), 2)
        self.assertIn("deepseek-ai/DeepSeek-V4-Flash-0731", model_test.CANDIDATE_MODELS)
        self.assertIn("zai-org/GLM-5.3-Flash", model_test.CANDIDATE_MODELS)

    def test_retired_minimax_model_is_rejected_before_network_call(self):
        with patch("scripts.stickman.model_test.urllib.request.urlopen") as call:
            with self.assertRaises(ValueError):
                model_test.test_model("MiniMaxAI/MiniMax-M2.7", "secret")
            call.assert_not_called()

    def test_rejects_unknown_model_before_network_call(self):
        with patch("scripts.stickman.model_test.urllib.request.urlopen") as call:
            with self.assertRaises(ValueError):
                model_test.test_model("unapproved/model", "secret")
            call.assert_not_called()

    def test_rejects_missing_key_before_network_call(self):
        with patch("scripts.stickman.model_test.urllib.request.urlopen") as call:
            with self.assertRaises(ValueError):
                model_test.test_model(model_test.CANDIDATE_MODELS[0], "")
            call.assert_not_called()

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_successful_request_is_valid_and_reports_safe_usage(self, open_url):
        open_url.return_value = FakeResponse(provider_payload(
            usage={"prompt_tokens": 12, "completion_tokens": 5, "total_tokens": 17}
        ))
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "secret-key")
        self.assertTrue(result["accepted"])
        self.assertTrue(result["response_valid"])
        self.assertEqual(result["http_status"], 200)
        self.assertEqual(result["usage"]["total_tokens"], 17)
        self.assertNotIn("secret-key", json.dumps(result))
        self.assertEqual(open_url.call_count, 1)
        request = open_url.call_args.args[0]
        self.assertEqual(request.full_url, model_test.API_URL)
        self.assertEqual(request.get_header("Authorization"), "Bearer secret-key")
        self.assertEqual(json.loads(request.data)["model"], model_test.CANDIDATE_MODELS[0])

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_malformed_model_content_is_not_valid(self, open_url):
        open_url.return_value = FakeResponse(provider_payload("not-json"))
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertTrue(result["accepted"])
        self.assertFalse(result["response_valid"])
        self.assertEqual(result["error"], "invalid_model_json")

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_http_error_records_status_without_provider_body(self, open_url):
        open_url.side_effect = urllib.error.HTTPError(
            model_test.API_URL, 404, "not found", {}, io.BytesIO(b"secret provider detail")
        )
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertEqual(result["http_status"], 404)
        self.assertEqual(result["error"], "endpoint_or_model_not_found")
        self.assertEqual(result["failure_phase"], "response_headers")
        self.assertFalse(result["accepted"])
        self.assertNotIn("secret provider detail", json.dumps(result))
        self.assertEqual(open_url.call_count, 1)

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_network_error_is_sanitized(self, open_url):
        open_url.side_effect = urllib.error.URLError("private network detail")
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertEqual(result["error"], "network_error")
        self.assertEqual(result["failure_phase"], "response_headers")
        self.assertNotIn("private network detail", json.dumps(result))

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_direct_header_timeout_is_reported_separately(self, open_url):
        open_url.side_effect = socket.timeout("private header timeout detail")
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertEqual(open_url.call_count, 1)
        self.assertEqual(result["error"], "response_headers_timeout")
        self.assertEqual(result["failure_phase"], "response_headers")
        self.assertIsNone(result["response_body_ms"])
        self.assertNotIn("private header timeout detail", json.dumps(result))

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_wrapped_socket_timeout_is_reported_as_header_timeout(self, open_url):
        open_url.side_effect = urllib.error.URLError(
            socket.timeout("private wrapped timeout detail")
        )
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertEqual(result["error"], "response_headers_timeout")
        self.assertEqual(result["failure_phase"], "response_headers")
        self.assertNotIn("private wrapped timeout detail", json.dumps(result))

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_response_body_timeout_is_distinguished(self, open_url):
        class SlowBody(FakeResponse):
            def read(self, size=-1):
                raise socket.timeout("private body timeout detail")

        open_url.return_value = SlowBody(b"")
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertEqual(open_url.call_count, 1)
        self.assertEqual(result["error"], "response_body_timeout")
        self.assertEqual(result["failure_phase"], "response_body")
        self.assertIsInstance(result["response_headers_ms"], int)
        self.assertIsInstance(result["response_body_ms"], int)
        self.assertNotIn("private body timeout detail", json.dumps(result))

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_success_records_separate_header_and_body_timings(self, open_url):
        open_url.return_value = FakeResponse(provider_payload())
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertTrue(result["response_valid"])
        self.assertIsInstance(result["response_headers_ms"], int)
        self.assertIsInstance(result["response_body_ms"], int)
        self.assertIsNone(result["failure_phase"])

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_http_statuses_have_safe_conservative_labels(self, open_url):
        expected = {
            400: "request_rejected",
            401: "authentication_failed",
            403: "permission_denied",
            404: "endpoint_or_model_not_found",
            408: "provider_request_timeout",
            422: "request_rejected",
            429: "rate_limited_or_quota_exceeded",
            503: "provider_server_error",
        }
        for status, label in expected.items():
            with self.subTest(status=status):
                open_url.side_effect = urllib.error.HTTPError(
                    model_test.API_URL, status, "private provider detail", {},
                    io.BytesIO(b"private provider response body"),
                )
                result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
                self.assertEqual(result["http_status"], status)
                self.assertEqual(result["error"], label)
                self.assertEqual(result["failure_phase"], "response_headers")
                self.assertNotIn("private provider", json.dumps(result))

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_invalid_provider_json_is_classified_without_body_leak(self, open_url):
        open_url.return_value = FakeResponse(b"private invalid response")
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertEqual(result["error"], "invalid_response_json")
        self.assertEqual(result["failure_phase"], "response_validation")
        self.assertNotIn("private invalid response", json.dumps(result))

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_missing_model_content_is_classified(self, open_url):
        open_url.return_value = FakeResponse(json.dumps({"choices": []}).encode())
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertEqual(result["error"], "missing_model_content")
        self.assertEqual(result["failure_phase"], "response_validation")

    @patch("scripts.stickman.model_test.urllib.request.urlopen")
    def test_response_too_large_is_classified(self, open_url):
        open_url.return_value = FakeResponse(b"x" * (model_test.MAX_RESPONSE_BYTES + 1))
        result = model_test.test_model(model_test.CANDIDATE_MODELS[0], "key")
        self.assertEqual(result["error"], "response_too_large")
        self.assertEqual(result["failure_phase"], "response_validation")

    @patch("scripts.stickman.model_test.test_model")
    def test_comparison_calls_each_model_exactly_once_even_if_one_fails(self, test_one):
        test_one.side_effect = [
            {"model": model_test.CANDIDATE_MODELS[0], "accepted": True},
            {"model": model_test.CANDIDATE_MODELS[1], "accepted": False},
        ]
        report = model_test.run_comparison("key")
        self.assertEqual(test_one.call_count, 2)
        self.assertEqual(
            [call.args[0] for call in test_one.call_args_list],
            list(model_test.CANDIDATE_MODELS),
        )
        self.assertEqual(len(report["results"]), 2)
        self.assertEqual(
            report["request_policy"], "exactly_one_request_per_model_no_retries"
        )

    @patch("scripts.stickman.model_test.test_model")
    def test_comparison_stops_before_requests_when_key_missing(self, test_one):
        with patch.dict("os.environ", {"GONKA_API_KEY": ""}):
            with self.assertRaises(ValueError):
                model_test.run_comparison()
        test_one.assert_not_called()


    @patch("scripts.stickman.model_test.run_comparison")
    def test_cli_prints_only_safe_json_report(self, run):
        run.return_value = {
            "diagnostic": "stickman_gonka_model_comparison",
            "request_policy": "exactly_one_request_per_model_no_retries",
            "results": [{"model": "candidate", "accepted": True}],
        }
        with patch("builtins.print") as output:
            self.assertEqual(model_test.main(), 0)
        printed = output.call_args.args[0]
        parsed = json.loads(printed)
        self.assertTrue(parsed["completed"])
        self.assertNotIn("raw_response", printed)

    @patch("scripts.stickman.model_test.run_comparison")
    def test_cli_sanitizes_missing_key_error(self, run):
        run.side_effect = ValueError("GONKA_API_KEY is missing")
        with patch("builtins.print") as output:
            self.assertEqual(model_test.main(), 2)
        parsed = json.loads(output.call_args.args[0])
        self.assertEqual(parsed["error"], "configuration_error")
        self.assertNotIn("GONKA_API_KEY", output.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
