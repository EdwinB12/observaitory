"""A polite HTTP client: identifies itself, waits when asked to, and retries a few times."""

import time
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx

USER_AGENT = "observaitory-bot (+https://github.com/Romain-Thomas-Shef/observaitory)"
ATTEMPTS = 5
# Asked to wait longer than this, we stop and leave it to the next daily run.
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
    """Fetch a URL. Temporary failures are retried; anything else raises an error, and so does
    being asked to wait too long."""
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


def _asked_wait(response: httpx.Response) -> float | None:
    """The seconds we are asked to wait: a number, or a date to wait until."""
    asked = response.headers.get("Retry-After", "").strip()
    if asked.isascii() and asked.isdigit():
        return float(asked)
    try:
        until = parsedate_to_datetime(asked)
    except ValueError:
        return None
    if until.tzinfo is None:
        until = until.replace(tzinfo=UTC)
    return (until - datetime.now(UTC)).total_seconds()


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
            asked = _asked_wait(response)
            if asked is not None and asked > LONGEST_WAIT:
                raise httpx.HTTPStatusError(
                    f"{response.status_code} for {response.url}: asked to wait {asked:.0f} seconds,"
                    " so left to the next run",
                    request=response.request,
                    response=response,
                )
            wait = max(wait, asked or 0)
        sleep(wait)
    raise AssertionError("unreachable")
