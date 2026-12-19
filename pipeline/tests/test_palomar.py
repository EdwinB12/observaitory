"""Tests against real Palomar answers; see fixtures/palomar/README.md."""

import json
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import pytest

from pipeline.config import Source
from pipeline.records import Record
from pipeline.sources import palomar
from pipeline.sources.base import Listing

FIXTURES = Path(__file__).parent / "fixtures" / "palomar"
NOW = datetime(2026, 12, 19, 4, tzinfo=UTC)
SOURCE = Source(
    key="palomar",
    name="Palomar",
    adapter="palomar",
    field="mathematics",
    homepage="https://palomar-registry.org",
    enabled=True,
)
SHORTENED = "PALOMAR-2026-11-27-000016"


class FakePalomar:
    """Answers from the saved files, two entries per page, and remembers what was asked."""

    def __init__(self) -> None:
        self.entries = json.loads((FIXTURES / "results.json").read_text())
        self.total = len(self.entries)
        self.conflicts = 0  # how many listings to answer with 409
        self.requests: list[httpx.Request] = []
        self.client = httpx.Client(transport=httpx.MockTransport(self.answer))

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path.startswith("/entries/"):
            return httpx.Response(200, text=(FIXTURES / "abbreviated-entry.json").read_text())
        assert path == "/api/v1/results"
        start = int(request.url.params.get("cursor", 0))
        if start and self.conflicts:
            self.conflicts -= 1
            return httpx.Response(409, json={"message": "the registry changed"})
        more = start + 2 < len(self.entries)
        return httpx.Response(
            200,
            json={
                "entries": self.entries[start : start + 2],
                "totals": {"results": self.total, "projects": self.total},
                "next": str(start + 2) if more else None,
                "previous": None,
            },
        )

    def fetch(self, known: dict[str, str | None] | None = None) -> Listing:
        return palomar.fetch(SOURCE, known or {}, self.client, NOW)


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(palomar, "sleep", lambda _: None)
    monkeypatch.setattr("pipeline.http.time.sleep", lambda _: None)


@pytest.fixture
def site() -> FakePalomar:
    return FakePalomar()


@pytest.fixture
def records(site: FakePalomar) -> dict[str, Record]:
    return {r.source_id: r for raw in site.fetch().changed for r in palomar.to_records(SOURCE, raw)}


def test_every_entry_is_one_result(records: dict[str, Record]) -> None:
    assert len(records) == 5
    assert {r.kind for r in records.values()} == {"result"}


def test_entry(records: dict[str, Record]) -> None:
    entry = records["PALOMAR-2026-12-18-000181"]
    assert entry == Record(
        record_id="palomar:PALOMAR-2026-12-18-000181",
        source="palomar",
        source_id="PALOMAR-2026-12-18-000181",
        url="https://palomar-registry.org/entry?id=PALOMAR-2026-12-18-000181",
        title=entry.title,
        field="mathematics",
        subfield="Computer science",
        kind="result",
        identifiers=entry.identifiers,
        published_at=datetime(2026, 12, 18, tzinfo=UTC),
        fetched_at=NOW,
        fingerprint=entry.fingerprint,
    )
    assert entry.identifiers[0] == "arXiv class: cs.IT"
    assert entry.title and "[redacted]" not in entry.title


def test_areas_are_groups_of_the_first_arxiv_class(records: dict[str, Record]) -> None:
    assert records["PALOMAR-2026-12-18-000137"].subfield == "Quantum physics"
    assert records["PALOMAR-2026-12-11-000012"].subfield == "Mathematics"
    assert palomar._group(["astro-ph.EP"]) == "Other"
    assert palomar._group([]) is None


def test_a_revised_entry_keeps_its_first_registration(records: dict[str, Record]) -> None:
    first = records["PALOMAR-2026-08-08-000001"]
    assert first.published_at == datetime(2026, 8, 8, tzinfo=UTC)


def test_a_shortened_title_is_read_whole(site: FakePalomar) -> None:
    full = json.loads((FIXTURES / "abbreviated-entry.json").read_text())["title"]
    shortened = next(e for e in site.entries if e["id"] == SHORTENED)
    shortened["title"] = full[:20] + "…"
    records = {raw.source_id: raw for raw in site.fetch().changed}
    assert json.loads(records[SHORTENED].text)["title"] == full


def test_no_names_are_kept(site: FakePalomar) -> None:
    for raw in site.fetch().changed:
        for hidden in ("[redacted]", "owner-", "[left out]", "repository"):
            assert hidden not in raw.text


def test_unchanged_entries_are_not_kept_again(site: FakePalomar) -> None:
    first = site.fetch()
    before = len(site.requests)
    second = site.fetch(dict(first.listed))
    assert second.listed == first.listed
    assert second.changed == []
    assert not [r for r in site.requests[before:] if r.url.path.startswith("/entries/")]


def test_a_new_version_is_a_change(site: FakePalomar) -> None:
    known = dict(site.fetch().listed)
    site.entries[0]["version"] = 2
    assert [raw.source_id for raw in site.fetch(known).changed] == ["PALOMAR-2026-12-18-000181"]


def test_contributors_are_counted_by_repository_owner(site: FakePalomar) -> None:
    site.entries[1]["source"]["repository"] = site.entries[0]["source"]["repository"]
    listing = site.fetch()
    assert listing.contributors == 4
    assert listing.contributor_history[date(2026, 8, 8)] == 1
    assert listing.contributor_history[date(2026, 12, 19)] == 4
    assert site.fetch({"palomar:x": "y"}).contributor_history == {}


def test_a_changing_registry_is_read_again(site: FakePalomar) -> None:
    site.conflicts = 1
    assert len(site.fetch().listed) == 5


def test_a_list_cut_short_stops_the_run(site: FakePalomar) -> None:
    site.total = 6
    with pytest.raises(RuntimeError, match="listed 5 entries"):
        site.fetch()
    starts = [r for r in site.requests if "cursor" not in r.url.params]
    assert len(starts) == palomar.LISTINGS


def test_requests_are_spaced(monkeypatch: pytest.MonkeyPatch, site: FakePalomar) -> None:
    pauses: list[float] = []
    monkeypatch.setattr(palomar, "sleep", pauses.append)
    site.fetch()
    assert pauses == [palomar.PAUSE] * len(site.requests)
