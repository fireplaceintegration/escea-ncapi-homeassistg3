"""Small async client for the Escea NCAPI (HTTP, port 80).

Protocol summary (document 640051_0):
  * GET  http://<ip>/                 -> JSON object with the whole fire state
  * POST http://<ip>/?key=value&...   -> change settings (query parameters, no body)

The fire answers "408 Request Timeout" if it is asked too often, so this client
(a) sends one request at a time, (b) leaves a short gap between requests and
(c) retries a couple of times when it gets a 408.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import aiohttp

from .const import MAX_TEMP_DECI_C, MIN_TEMP_DECI_C

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=8)
MIN_REQUEST_GAP = 0.5  # seconds between any two requests to the same fire
BUSY_RETRIES = 2  # extra attempts after a 408
BUSY_RETRY_DELAY = 1.0  # seconds


class EsceaError(Exception):
    """Base error for the Escea client."""


class EsceaConnectionError(EsceaError):
    """The fire could not be reached, or is too busy right now."""


class EsceaResponseError(EsceaError):
    """The fire replied with something we did not expect (or rejected a command)."""


class EsceaClient:
    """Talk to one fire."""

    def __init__(self, session: aiohttp.ClientSession, host: str) -> None:
        self._session = session
        self._host = host
        self._url = f"http://{host}/"
        self._lock = asyncio.Lock()
        self._last_request = 0.0

    @property
    def host(self) -> str:
        return self._host

    async def _do(self, method: str, params: dict[str, str] | None, want_json: bool):
        """Send a request with throttling and 408 retries. Returns (status, body)."""
        async with self._lock:
            for attempt in range(BUSY_RETRIES + 1):
                wait = MIN_REQUEST_GAP - (time.monotonic() - self._last_request)
                if wait > 0:
                    await asyncio.sleep(wait)
                try:
                    async with self._session.request(
                        method, self._url, params=params, timeout=REQUEST_TIMEOUT
                    ) as resp:
                        self._last_request = time.monotonic()
                        status = resp.status
                        body = None
                        if status == 200 and want_json:
                            body = await resp.json(content_type=None)
                except (aiohttp.ClientError, asyncio.TimeoutError) as err:
                    self._last_request = time.monotonic()
                    raise EsceaConnectionError(
                        f"Cannot reach fire at {self._host}: {err}"
                    ) from err
                except ValueError as err:
                    raise EsceaResponseError(f"Fire returned invalid JSON: {err}") from err

                if status == 408 and attempt < BUSY_RETRIES:
                    await asyncio.sleep(BUSY_RETRY_DELAY)
                    continue
                return status, body
        raise EsceaConnectionError("unreachable")  # pragma: no cover

    async def async_get_state(self) -> dict[str, Any]:
        """Return the full state of the fire."""
        status, data = await self._do("GET", None, want_json=True)
        if status in (408, 503):
            raise EsceaConnectionError(f"Fire busy or not ready (HTTP {status})")
        if status != 200:
            raise EsceaResponseError(f"Unexpected HTTP status {status}")
        if not isinstance(data, dict) or "state" not in data:
            raise EsceaResponseError("Fire returned an unexpected payload")
        return data

    async def async_send(self, **params: bool | int) -> None:
        """Send one or more settings in a single POST (they may be chained)."""
        if not params:
            raise ValueError("No parameters to send")

        query: dict[str, str] = {}
        for key, value in params.items():
            if isinstance(value, bool):
                query[key] = "true" if value else "false"
            else:
                if key == "target_temp_deci_c" and not (
                    MIN_TEMP_DECI_C <= int(value) <= MAX_TEMP_DECI_C
                ):
                    raise ValueError(
                        f"Temperature must be {MIN_TEMP_DECI_C}-{MAX_TEMP_DECI_C} deci-C"
                    )
                query[key] = str(int(value))

        status, _ = await self._do("POST", query, want_json=False)
        if status in (408, 503):
            raise EsceaConnectionError(f"Fire busy or not ready (HTTP {status})")
        if status != 200:
            raise EsceaResponseError(f"Fire rejected the command (HTTP {status})")
