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


def test_it_gives_up_in_the_end() -> None:
    with pytest.raises(httpx.HTTPStatusError):
        get(client(*[httpx.Response(503)] * 5), "https://example.org", sleep=lambda _: None)


def test_other_errors_are_not_retried() -> None:
    with pytest.raises(httpx.HTTPStatusError):
        get(client(httpx.Response(404)), "https://example.org")


def test_the_client_says_who_it_is() -> None:
    assert new_client().headers["User-Agent"] == USER_AGENT
