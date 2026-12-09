"""Offline-testable Pollinations image client with bounded retries.

This module is opt-in only. Importing it performs no network request.
"""
from __future__ import annotations

import math
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable

from scripts.stickman.pollinations_credentials import (
    PollinationsCredentialError,
    get_pollinations_api_key,
)


_ENDPOINT = "https://gen.pollinations.ai/image/"
_RETRYABLE_STATUS_CODES = frozenset({500, 502, 503, 504})
_MAX_TOTAL_ATTEMPTS = 3


class _RequestPacer:
    """Thread-safe minimum interval between outbound request start slots."""

    def __init__(
        self,
        monotonic: Callable[[], float] | None = None,
        sleep: Callable[[float], None] | None = None,
        interval: float = 5.0,
    ) -> None:
        self._monotonic = monotonic or time.monotonic
        self._sleep = sleep or time.sleep
        self._interval = interval
        self._lock = threading.Lock()
        self._last_request_started: float | None = None

    def wait_for_slot(self) -> None:
        """Wait until five seconds have elapsed since the previous slot."""
        with self._lock:
            if self._last_request_started is None:
                self._last_request_started = self._monotonic()
                return

            while True:
                now = self._monotonic()
                remaining = self._interval - (now - self._last_request_started)
                if remaining <= 0:
                    self._last_request_started = now
                    return
                self._sleep(remaining)


_DEFAULT_REQUEST_PACER = _RequestPacer()


class PollinationsClientError(RuntimeError):
    """A provider failure with safe, non-sensitive diagnostics."""

    def __init__(self, category: str, status_code: int | None = None):
        self.category = category
        self.status_code = status_code
        if status_code is not None:
            message = f"Pollinations image request failed (HTTP {status_code})"
        elif category == "credentials":
            message = "Pollinations image client credentials are unavailable or invalid"
        elif category == "transport":
            message = "Pollinations image request failed due to a transport error"
        else:
            message = "Pollinations image request failed"
        super().__init__(message)


@dataclass(frozen=True)
class PollinationsImageResponse:
    """Image bytes and non-sensitive HTTP response metadata."""

    image_bytes: bytes
    content_type: str | None
    status_code: int


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject redirects so bearer credentials cannot follow another origin."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def _backoff_seconds(retry_index: int) -> int:
    """Return bounded exponential backoff for a zero-based retry index."""
    if not isinstance(retry_index, int) or isinstance(retry_index, bool):
        raise ValueError("retry_index must be an integer")
    if retry_index < 0:
        raise ValueError("retry_index cannot be negative")
    return min(2 ** retry_index, 2)


class PollinationsImageClient:
    """Make explicit, bounded image requests to the verified Pollinations API."""

    def __init__(
        self,
        api_key: str | None = None,
        timeout: float = 30.0,
        max_attempts: int = 3,
        *,
        _urlopen: Callable | None = None,
        _sleep: Callable[[float], None] | None = None,
        _request_pacer: _RequestPacer | None = None,
    ) -> None:
        if (
            not isinstance(timeout, (int, float))
            or isinstance(timeout, bool)
            or not math.isfinite(timeout)
            or timeout <= 0
        ):
            raise ValueError("timeout must be a finite positive number")
        if (
            not isinstance(max_attempts, int)
            or isinstance(max_attempts, bool)
            or not 1 <= max_attempts <= _MAX_TOTAL_ATTEMPTS
        ):
            raise ValueError("max_attempts must be between 1 and 3")

        self.timeout = float(timeout)
        self.max_attempts = max_attempts
        self._api_key = api_key
        self._sleep = _sleep or time.sleep
        self._request_pacer = _request_pacer or _DEFAULT_REQUEST_PACER
        self._opener = None
        if _urlopen is None:
            self._opener = urllib.request.build_opener(_NoRedirectHandler())
            self._urlopen = self._open_without_redirects
        else:
            self._urlopen = _urlopen

    def _open_without_redirects(self, request, timeout):
        return self._opener.open(request, timeout=timeout)

    def _get_api_key(self) -> str:
        environment = (
            None
            if self._api_key is None
            else {"POLLINATIONS_API_KEY": self._api_key}
        )
        try:
            return get_pollinations_api_key(environment)
        except PollinationsCredentialError:
            raise PollinationsClientError("credentials") from None

    def generate_image(self, prompt: str) -> PollinationsImageResponse:
        """Request one image, retrying only explicitly transient failures."""
        if not isinstance(prompt, str):
            raise TypeError("prompt must be a string")
        if not prompt.strip():
            raise ValueError("prompt must be a non-empty string")

        api_key = self._get_api_key()
        encoded_prompt = urllib.parse.quote(prompt, safe="")
        request = urllib.request.Request(
            _ENDPOINT + encoded_prompt,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "image/*",
            },
            method="GET",
        )

        for attempt in range(self.max_attempts):
            try:
                self._request_pacer.wait_for_slot()
                with self._urlopen(request, timeout=self.timeout) as response:
                    image_bytes = response.read()
                    if not isinstance(image_bytes, bytes):
                        raise TypeError("image response body was not bytes")
                    status_code = response.getcode()
                    if status_code is None:
                        status_code = getattr(response, "status", 200)
                    headers = getattr(response, "headers", None)
                    content_type = (
                        headers.get("Content-Type")
                        if headers is not None
                        else None
                    )
                    if content_type is None and hasattr(response, "getheader"):
                        content_type = response.getheader("Content-Type")
                    return PollinationsImageResponse(
                        image_bytes=image_bytes,
                        content_type=content_type,
                        status_code=int(status_code),
                    )
            except urllib.error.HTTPError as error:
                status_code = error.code
                if (
                    status_code in _RETRYABLE_STATUS_CODES
                    and attempt + 1 < self.max_attempts
                ):
                    self._sleep(_backoff_seconds(attempt))
                    continue
                raise PollinationsClientError(
                    "http", status_code=status_code
                ) from None
            except (
                urllib.error.URLError,
                TimeoutError,
                socket.timeout,
                ConnectionError,
            ):
                if attempt + 1 < self.max_attempts:
                    self._sleep(_backoff_seconds(attempt))
                    continue
                raise PollinationsClientError("transport") from None
            except Exception:
                raise PollinationsClientError("transport") from None

        # The bounded loop always returns or raises; this is defensive only.
        raise PollinationsClientError("transport")
