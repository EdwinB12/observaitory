from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest

from pipeline.http import USER_AGENT, get, new_client


def client(*answers: httpx.Response | Exception) -> httpx.Client:
    """A client that gives these answers in order."""
    queue = list(answers)

    def handle(_: httpx.Request) -> httpx.Response:
        answer = queue.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    return httpx.Client(transport=httpx.MockTransport(handle))


def test_temporary_failures_are_retried_after_the_time_asked() -> None:
    waits: list[float] = []
    answers = client(
        httpx.Response(429, headers={"Retry-After": "7"}),
        httpx.ConnectError("offline"),
        httpx.Response(200, text="ok"),
    )
    assert get(answers, "https://example.org", sleep=waits.append).text == "ok"
    assert waits == [7, 4]


def asked(retry_after: str) -> httpx.Response:
    return httpx.Response(503, headers={"Retry-After": retry_after})


def in_seconds(seconds: int) -> str:
    """A date that many seconds from now, as servers write it."""
    return format_datetime(datetime.now(UTC) + timedelta(seconds=seconds), usegmt=True)


def test_a_wait_until_a_date_is_followed() -> None:
    waits: list[float] = []
    answers = client(asked(in_seconds(60)), httpx.Response(200))
    get(answers, "https://example.org", sleep=waits.append)
    assert waits == [pytest.approx(60, abs=2)]


@pytest.mark.parametrize("retry_after", ["", "soon", "0", in_seconds(-60)])
def test_without_a_wait_to_follow_it_uses_its_own(retry_after: str) -> None:
    waits: list[float] = []
    get(client(asked(retry_after), httpx.Response(200)), "https://example.org", sleep=waits.append)
    assert waits == [2]


def test_the_longest_wait_is_followed() -> None:
    waits: list[float] = []
    get(client(asked("120"), httpx.Response(200)), "https://example.org", sleep=waits.append)
    assert waits == [120]


@pytest.mark.parametrize("retry_after", ["121", in_seconds(3600)])
def test_asked_to_wait_too_long_it_stops_without_trying_again(retry_after: str) -> None:
    waits: list[float] = []
    # A second request would fail, as there is no second answer.
    with pytest.raises(httpx.HTTPStatusError, match="asked to wait .* left to the next run"):
        get(client(asked(retry_after)), "https://example.org", sleep=waits.append)
    assert waits == []


def test_it_gives_up_in_the_end() -> None:
    with pytest.raises(httpx.HTTPStatusError):
        get(client(*[httpx.Response(503)] * 5), "https://example.org", sleep=lambda _: None)


def test_other_errors_are_not_retried() -> None:
    with pytest.raises(httpx.HTTPStatusError):
        get(client(httpx.Response(404)), "https://example.org")


def test_the_client_says_who_it_is() -> None:
    assert new_client().headers["User-Agent"] == USER_AGENT
