"""Tests against real whataifound entries; see fixtures/whataifound/README.md."""

import json
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from pipeline.config import Source
from pipeline.crossmatch import keys
from pipeline.records import Record
from pipeline.sources import whataifound
from pipeline.sources.base import Listing

FIXTURES = Path(__file__).parent / "fixtures" / "whataifound"
NOW = datetime(2026, 12, 19, 4, tzinfo=UTC)
SOURCE = Source(
    key="whataifound",
    name="whataifound",
    adapter="whataifound",
    field="many",
    homepage="https://whataifound.org",
    enabled=True,
)


class FakeSite:
    """Answers the saved data file, and remembers what was asked."""

    def __init__(self) -> None:
        self.entries = json.loads((FIXTURES / "entries.json").read_text())
        self.requests: list[httpx.Request] = []
        self.client = httpx.Client(transport=httpx.MockTransport(self.answer))

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert str(request.url) == whataifound.ENTRIES
        return httpx.Response(200, json=self.entries)

    def fetch(self, known: dict[str, str | None] | None = None) -> Listing:
        return whataifound.fetch(SOURCE, known or {}, self.client, NOW)


@pytest.fixture
def site() -> FakeSite:
    return FakeSite()


def records(listing: Listing) -> dict[str, Record]:
    return {r.source_id: r for raw in listing.changed for r in whataifound.to_records(SOURCE, raw)}


def test_every_entry_is_one_result(site: FakeSite) -> None:
    found = records(site.fetch())
    assert len(found) == 6
    assert all(r.kind == "result" and r.status == "active" for r in found.values())
    assert len(site.requests) == 1


def test_entry_record(site: FakeSite) -> None:
    entry = records(site.fetch())["2026-07-22-dinitz-garg-goemans"]
    assert entry.url == "https://whataifound.org/finding/2026-07-22-dinitz-garg-goemans"
    assert entry.title == "Counterexample to the Dinitz–Garg–Goemans conjecture"
    # Dated by when whataifound listed it, not by the result's own date (22 July).
    assert entry.published_at == datetime(2026, 7, 24, tzinfo=UTC)
    assert entry.field == "computer_science"
    assert entry.subfield == "Computer science"


def test_fields_outside_mathematics(site: FakeSite) -> None:
    assert records(site.fetch())["2020-02-20-halicin"].field == "medicine"


def test_nothing_about_people_grades_or_notes_is_kept(site: FakeSite) -> None:
    for raw in site.fetch().changed:
        assert set(json.loads(raw.text)) == {"title", "field", "links", "ai"}
        assert "person-" not in raw.text and "left out" not in raw.text


def test_declared_ai(site: FakeSite) -> None:
    found = records(site.fetch())
    assert found["2026-07-22-dinitz-garg-goemans"].ai_models == ["GPT-5.6 Pro"]
    assert found["2026-10-12-dedekind-zeta-quasi-riemann"].ai_models == ["AxiomProver"]


def test_links_to_tracked_sources_are_the_same_work(site: FakeSite) -> None:
    found = records(site.fetch())
    hexagon = keys(found["2026-10-12-dedekind-zeta-quasi-riemann"])
    assert ("work", "hex:2610.00200") in hexagon
    assert ("work", "palomar:palomar-2026-10-13-000010") in hexagon
    # Other people's papers about a result, on arXiv, are not the same work.
    erdos = keys(found["2026-01-erdos-728"])
    assert not any(key.startswith("arxiv:") for _, key in erdos)
    assert ("problem", "erdos:728") in erdos


def test_unchanged_entries_are_not_kept_again(site: FakeSite) -> None:
    first = site.fetch()
    site.entries[0]["revisions"].append({"date": "2026-12-19", "kind": "check", "note": "x"})
    again = site.fetch(dict(first.listed))
    assert again.changed == []
    site.entries[0]["title"] = "Changed"
    assert [raw.source_id for raw in site.fetch(dict(first.listed)).changed] == [
        "2026-07-22-dinitz-garg-goemans"
    ]
