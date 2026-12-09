"""Stage 4.3 Pollinations client contract tests; all transport is mocked."""
import importlib
import os
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request


class FakeResponse:
    def __init__(self, body=b"image-bytes", headers=None, status=200):
        self.body = body
        self.headers = headers or {"Content-Type": "image/png"}
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body

    def getheader(self, name, default=None):
        return self.headers.get(name, default)

    def getcode(self):
        return self.status


class FakeClock:
    """Thread-safe monotonic clock; fake sleep advances time without waiting."""
    def __init__(self):
        self.current = 0.0
        self.sleeps = []
        self.lock = threading.Lock()

    def monotonic(self):
        with self.lock:
            return self.current

    def sleep(self, seconds):
        with self.lock:
            self.sleeps.append(seconds)
            self.current += seconds

    def advance(self, seconds):
        with self.lock:
            self.current += seconds


class PollinationsClientTests(unittest.TestCase):
    def client_api(self):
        try:
            return importlib.import_module(
                "scripts.stickman.assets.pollinations_client"
            )
        except ModuleNotFoundError as error:
            if error.name != "scripts.stickman.assets.pollinations_client":
                raise
            self.fail("Pollinations image client module has not been implemented")

    def make_client(self, api, transport, sleep=None, **kwargs):
        options = {"api_key": "sk_test_placeholder", "_urlopen": transport}
        if hasattr(api, "_RequestPacer"):
            clock = FakeClock()
            options["_request_pacer"] = api._RequestPacer(
                monotonic=clock.monotonic, sleep=clock.sleep
            )
        if sleep is not None:
            options["_sleep"] = sleep
        options.update(kwargs)
        return api.PollinationsImageClient(**options)

    def test_pacer_first_request_is_immediate_and_second_waits_remaining(self):
        api = self.client_api()
        clock = FakeClock()
        pacer = api._RequestPacer(monotonic=clock.monotonic, sleep=clock.sleep)

        pacer.wait_for_slot()
        clock.advance(2.0)
        pacer.wait_for_slot()

        self.assertEqual(clock.sleeps, [3.0])
        self.assertEqual(clock.monotonic(), 5.0)

    def test_separate_default_clients_share_the_same_pacer(self):
        api = self.client_api()
        clock = FakeClock()
        shared_pacer = api._RequestPacer(
            monotonic=clock.monotonic, sleep=clock.sleep
        )
        starts = []

        def transport(request, timeout):
            starts.append(clock.monotonic())
            return FakeResponse()

        with patch.object(api, "_DEFAULT_REQUEST_PACER", shared_pacer):
            first = api.PollinationsImageClient(
                api_key="sk_test_placeholder", _urlopen=transport
            )
            second = api.PollinationsImageClient(
                api_key="sk_test_placeholder", _urlopen=transport
            )
            first.generate_image("first")
            clock.advance(2.0)
            second.generate_image("second")

        self.assertEqual(starts, [0.0, 5.0])
        self.assertEqual(clock.sleeps, [3.0])

    def test_retry_attempt_is_paced_after_existing_backoff(self):
        api = self.client_api()
        clock = FakeClock()
        pacer = api._RequestPacer(monotonic=clock.monotonic, sleep=clock.sleep)
        starts = []
        outcomes = [URLError("temporary"), FakeResponse()]

        def transport(request, timeout):
            starts.append(clock.monotonic())
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        client = self.make_client(
            api, transport, sleep=clock.sleep, _request_pacer=pacer
        )
        result = client.generate_image("retry pacing")

        self.assertEqual(result.status_code, 200)
        self.assertEqual(starts, [0.0, 5.0])
        self.assertEqual(clock.sleeps, [1, 4.0])

    def test_concurrent_callers_reserve_slots_at_least_five_seconds_apart(self):
        api = self.client_api()
        clock = FakeClock()
        pacer = api._RequestPacer(monotonic=clock.monotonic, sleep=clock.sleep)
        starts = []
        starts_lock = threading.Lock()
        barrier = threading.Barrier(4)

        def caller():
            barrier.wait()
            pacer.wait_for_slot()
            with starts_lock:
                starts.append(clock.monotonic())

        threads = [threading.Thread(target=caller) for _ in range(3)]
        for thread in threads:
            thread.start()
        barrier.wait()
        for thread in threads:
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())

        ordered = sorted(starts)
        self.assertEqual(len(ordered), 3)
        self.assertTrue(
            all(right - left >= 5.0 for left, right in zip(ordered, ordered[1:]))
        )

    def test_default_redirect_handler_rejects_redirects(self):
        api = self.client_api()
        handler = api._NoRedirectHandler()
        request = Request("https://gen.pollinations.ai/image/test")

        redirected = handler.redirect_request(
            request,
            None,
            302,
            "Found",
            {},
            "https://unexpected.example/image/test",
        )

        self.assertIsNone(redirected)

    def test_success_returns_bytes_and_safe_response_metadata(self):
        api = self.client_api()
        response = FakeResponse(b"\x89PNG", status=200)
        client = self.make_client(api, lambda request, timeout: response)
        result = client.generate_image("a clothed cartoon stickman")

        self.assertEqual(result.image_bytes, b"\x89PNG")
        self.assertEqual(result.content_type, "image/png")
        self.assertEqual(result.status_code, 200)

    def test_prompt_is_encoded_as_one_path_segment(self):
        api = self.client_api()
        captured = {}
        def transport(request, timeout):
            captured["url"] = request.full_url
            return FakeResponse()
        client = self.make_client(api, transport)

        client.generate_image("cats / dogs? & birds")

        self.assertIn("cats%20%2F%20dogs%3F%20%26%20birds", captured["url"])
        self.assertTrue(captured["url"].startswith(
            "https://gen.pollinations.ai/image/"
        ))

    def test_request_uses_bearer_auth_without_putting_key_in_url(self):
        api = self.client_api()
        captured = {}
        def transport(request, timeout):
            captured["authorization"] = request.get_header("Authorization")
            captured["url"] = request.full_url
            return FakeResponse()
        client = self.make_client(api, transport, api_key="sk_private_test_value")

        client.generate_image("test prompt")

        self.assertEqual(captured["authorization"], "Bearer sk_private_test_value")
        self.assertNotIn("sk_private_test_value", captured["url"])

    def test_default_timeout_is_forwarded_to_transport(self):
        api = self.client_api()
        captured = {}
        def transport(request, timeout):
            captured["timeout"] = timeout
            return FakeResponse()
        client = self.make_client(api, transport)

        client.generate_image("test")

        self.assertEqual(captured["timeout"], 30.0)

    def test_custom_timeout_is_forwarded_to_transport(self):
        api = self.client_api()
        captured = {}
        def transport(request, timeout):
            captured["timeout"] = timeout
            return FakeResponse()
        client = self.make_client(api, transport, timeout=7.5)

        client.generate_image("test")

        self.assertEqual(captured["timeout"], 7.5)

    def test_missing_credential_fails_before_transport(self):
        api = self.client_api()
        transport_calls = []
        client = api.PollinationsImageClient(_urlopen=lambda *a, **k: transport_calls.append(a))

        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(api.PollinationsClientError):
                client.generate_image("test")

        self.assertEqual(transport_calls, [])

    def test_credential_reader_is_reused_and_invalid_key_fails_closed(self):
        api = self.client_api()
        transport_calls = []
        client = api.PollinationsImageClient(
            api_key="pk_public_not_server_key",
            _urlopen=lambda *a, **k: transport_calls.append(a),
        )

        with self.assertRaises(api.PollinationsClientError):
            client.generate_image("test")

        self.assertEqual(transport_calls, [])

    def test_connection_failure_retries_and_then_succeeds(self):
        api = self.client_api()
        outcomes = [URLError("temporary connection failure"), FakeResponse()]
        sleeps = []
        def transport(request, timeout):
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        client = self.make_client(api, transport, sleeps.append)

        result = client.generate_image("test")

        self.assertEqual(result.image_bytes, b"image-bytes")
        self.assertEqual(sleeps, [1])

    def test_timeout_failure_retries_and_then_succeeds(self):
        api = self.client_api()
        outcomes = [TimeoutError("temporary timeout"), FakeResponse()]
        sleeps = []
        def transport(request, timeout):
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        client = self.make_client(api, transport, sleeps.append)

        result = client.generate_image("test")

        self.assertEqual(result.status_code, 200)
        self.assertEqual(sleeps, [1])

    def test_attempt_count_is_bounded_by_configured_maximum(self):
        api = self.client_api()
        attempts = []
        sleeps = []
        def transport(request, timeout):
            attempts.append(1)
            raise URLError("offline")
        client = self.make_client(api, transport, sleeps.append, max_attempts=2)

        with self.assertRaises(api.PollinationsClientError):
            client.generate_image("test")

        self.assertEqual(len(attempts), 2)
        self.assertEqual(sleeps, [1])

    def test_default_attempt_count_is_three(self):
        api = self.client_api()
        attempts = []
        sleeps = []
        def transport(request, timeout):
            attempts.append(1)
            raise URLError("offline")
        client = self.make_client(api, transport, sleeps.append)

        with self.assertRaises(api.PollinationsClientError):
            client.generate_image("test")

        self.assertEqual(len(attempts), 3)
        self.assertEqual(sleeps, [1, 2])

    def test_backoff_is_exponential_and_capped_at_two_seconds(self):
        api = self.client_api()

        self.assertEqual(
            [api._backoff_seconds(index) for index in range(4)],
            [1, 2, 2, 2],
        )

    def test_attempt_configuration_cannot_exceed_three_total_attempts(self):
        api = self.client_api()

        with self.assertRaises(ValueError):
            api.PollinationsImageClient(
                api_key="sk_test_placeholder", max_attempts=4
            )

    def test_http_500_502_503_504_are_retried(self):
        api = self.client_api()
        for status in (500, 502, 503, 504):
            with self.subTest(status=status):
                attempts = []
                sleeps = []
                def transport(request, timeout):
                    attempts.append(1)
                    if len(attempts) == 1:
                        raise HTTPError(
                            request.full_url, status, "provider failure", {}, None
                        )
                    return FakeResponse()
                client = self.make_client(api, transport, sleeps.append)
                result = client.generate_image("test")
                self.assertEqual(result.status_code, 200)
                self.assertEqual(len(attempts), 2)
                self.assertEqual(sleeps, [1])

    def test_http_400_401_403_and_429_are_not_retried(self):
        api = self.client_api()
        for status in (400, 401, 403, 429):
            with self.subTest(status=status):
                attempts = []
                sleeps = []
                def transport(request, timeout):
                    attempts.append(1)
                    raise HTTPError(
                        request.full_url, status, "provider detail", {}, None
                    )
                client = self.make_client(api, transport, sleeps.append)

                with self.assertRaises(api.PollinationsClientError) as caught:
                    client.generate_image("private prompt")

                self.assertEqual(len(attempts), 1)
                self.assertEqual(sleeps, [])
                self.assertEqual(caught.exception.status_code, status)

    def test_http_error_message_does_not_leak_url_prompt_or_key(self):
        api = self.client_api()
        secret = "sk_do_not_leak_this"
        prompt = "private prompt phrase"
        def transport(request, timeout):
            raise HTTPError(
                request.full_url, 401, "sensitive provider body", {}, None
            )
        client = self.make_client(api, transport, api_key=secret)

        with self.assertRaises(api.PollinationsClientError) as caught:
            client.generate_image(prompt)

        message = str(caught.exception)
        self.assertNotIn(secret, message)
        self.assertNotIn(prompt, message)
        self.assertNotIn("gen.pollinations.ai", message)
        self.assertNotIn("sensitive provider body", message)

    def test_unexpected_transport_error_is_wrapped_without_raw_text(self):
        api = self.client_api()
        secret_text = "raw-secret-bearing-error"
        client = self.make_client(
            api, lambda request, timeout: (_ for _ in ()).throw(
                RuntimeError(secret_text)
            )
        )

        with self.assertRaises(api.PollinationsClientError) as caught:
            client.generate_image("test")

        self.assertNotIn(secret_text, str(caught.exception))

    def test_empty_and_whitespace_prompts_are_rejected_before_transport(self):
        api = self.client_api()
        calls = []
        client = self.make_client(
            api, lambda *args, **kwargs: calls.append(args)
        )

        for prompt in ("", "   ", "\n\t"):
            with self.subTest(prompt=repr(prompt)):
                with self.assertRaises((ValueError, api.PollinationsClientError)):
                    client.generate_image(prompt)

        self.assertEqual(calls, [])

    def test_non_string_prompt_is_rejected_before_transport(self):
        api = self.client_api()
        calls = []
        client = self.make_client(
            api, lambda *args, **kwargs: calls.append(args)
        )

        with self.assertRaises((TypeError, ValueError, api.PollinationsClientError)):
            client.generate_image(None)

        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
