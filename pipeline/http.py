"""A polite HTTP client: identifies itself, waits when asked to, and retries a few times."""

import time
from collections.abc import Callable

import httpx

USER_AGENT = "observaitory-bot (+https://github.com/Romain-Thomas-Shef/observaitory)"
ATTEMPTS = 5
LONGEST_WAIT = 120.0


def new_client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True)


def get(
    client: httpx.Client,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> httpx.Response:
    """Fetch a URL. Temporary failures are retried; anything else raises an error."""
    return _send(client, "GET", url, headers=headers, sleep=sleep)


def post(
    client: httpx.Client,
    url: str,
    *,
    json: object,
    headers: dict[str, str] | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> httpx.Response:
    """Send a query, such as to GitHub's GraphQL API, retried like `get`."""
    return _send(client, "POST", url, json=json, headers=headers, sleep=sleep)


def _send(
    client: httpx.Client,
    method: str,
    url: str,
    *,
    json: object = None,
    headers: dict[str, str] | None,
    sleep: Callable[[float], None],
) -> httpx.Response:
    for attempt in range(1, ATTEMPTS + 1):
        wait = 2.0**attempt
        try:
            response = client.request(method, url, json=json, headers=headers)
        except httpx.TransportError:
            if attempt == ATTEMPTS:
                raise
        else:
            temporary = response.status_code == 429 or response.status_code >= 500
            if not temporary or attempt == ATTEMPTS:
                return response.raise_for_status()
            asked = response.headers.get("Retry-After", "")
            wait = float(asked) if asked.isdigit() else wait
        sleep(min(wait, LONGEST_WAIT))
    raise AssertionError("unreachable")
