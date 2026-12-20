"""Tests against real openai/math files; see fixtures/openaimath/README.md."""

import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote

import httpx
import pytest

from pipeline.config import Source
from pipeline.records import Record
from pipeline.sources import openaimath
from pipeline.sources.base import Listing

FIXTURES = Path(__file__).parent / "fixtures" / "openaimath"
NOW = datetime(2026, 12, 19, 4, tzinfo=UTC)
NOV_24 = datetime(2026, 11, 24, 1, 20, 59, tzinfo=UTC)
NOV_25 = datetime(2026, 11, 25, 0, 4, 41, tzinfo=UTC)
DEC_20 = datetime(2026, 12, 20, 9, tzinfo=UTC)
SOURCE = Source(
    key="openaimath",
    name="openai/math",
    adapter="openaimath",
    field="mathematics",
    homepage="https://github.com/openai/math",
    enabled=True,
    settings={"repo": "openai/math"},
)
MILNE_FIRST = "Milnes-rationality-conjecture-for-abelian-varieties-September-23-2026"
MILNE_NOW = "Milnes-rationality-conjecture-for-abelian-varieties-October-7-2026"
MILNE_NEXT = "Milnes-rationality-conjecture-for-abelian-varieties-December-20-2026"
SELMER = "The-Selmer-converse-for-elliptic-curves-at-every-prime-October-7-2026"
SUNFLOWERS = "An-exponential-bound-for-sunflowers-November-24-2026"
VP_VNP = "VP-and-VNP-are-different-November-23-2026"
WITHDRAWAL = "Algebraicity-of-Weil-classes-on-split-abelian-eightfolds-September-18-2026"


class FakeGitHub:
    """Serves the saved files as commits of the repository, and remembers what was asked."""

    def __init__(self) -> None:
        self.commits: list[tuple[str, datetime, str]] = [
            ("c1", NOV_24, (FIXTURES / "contents-1.md").read_text()),
            ("c2", NOV_25, (FIXTURES / "contents-2.md").read_text()),
        ]
        self.readmes = {p.stem: p.read_text() for p in (FIXTURES / "readmes").glob("*.md")}
        self.deleted: set[str] = set()
        self.requests: list[httpx.Request] = []
        self.client = httpx.Client(transport=httpx.MockTransport(self.answer))

    def release(self, contents: str, at: datetime = DEC_20) -> None:
        self.commits.append((f"c{len(self.commits) + 1}", at, contents))

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        url = unquote(str(request.url))
        head = self.commits[-1]
        if url.endswith("/commits/HEAD"):
            return httpx.Response(200, json={"sha": head[0]})
        if "/commits?" in url:
            assert "path=CONTENTS.md" in url
            return httpx.Response(
                200,
                json=[
                    {"sha": sha, "commit": {"committer": {"date": at.isoformat()}}}
                    for sha, at, _ in reversed(self.commits)
                ],
            )
        sha, path = url.removeprefix("https://raw.githubusercontent.com/openai/math/").split("/", 1)
        if path == "CONTENTS.md":
            return httpx.Response(200, text=next(c for s, _, c in self.commits if s == sha))
        if path == "overview.tex":
            return httpx.Response(200, text=(FIXTURES / "overview.tex").read_text())
        folder = path.removeprefix("preprints/").removesuffix("/README.md")
        if folder in self.deleted:
            return httpx.Response(404)
        return httpx.Response(200, text=self.readmes.get(folder, self.readmes[MILNE_FIRST]))

    def fetch(self, known: dict[str, str | None] | None = None) -> Listing:
        return openaimath.fetch(SOURCE, known or {}, self.client, NOW)


@pytest.fixture
def site() -> FakeGitHub:
    return FakeGitHub()


def records(listing: Listing) -> dict[str, Record]:
    return {r.source_id: r for raw in listing.changed for r in openaimath.to_records(SOURCE, raw)}


def test_every_listed_manuscript_is_a_result(site: FakeGitHub) -> None:
    found = records(site.fetch())
    assert len(found) == 15
    assert all(r.kind == "result" and r.status == "active" for r in found.values())


def test_a_manuscript_is_kept_under_its_first_version(site: FakeGitHub) -> None:
    milne = records(site.fetch())[MILNE_FIRST]
    assert milne.record_id == f"openaimath:{MILNE_FIRST}"
    assert milne.url == f"https://github.com/openai/math/tree/main/preprints/{MILNE_NOW}"
    assert milne.title == "Milne's rationality conjecture for abelian varieties"
    assert milne.subfield == "Number theory"
    assert milne.identifiers == ["openai/math family: 001"]


def test_dates_come_from_the_first_release_listing_it(site: FakeGitHub) -> None:
    found = records(site.fetch())
    assert found[MILNE_FIRST].published_at == NOV_24
    assert found[SUNFLOWERS].published_at == NOV_25
    assert found[SUNFLOWERS].subfield == "Theoretical computer science"


def test_a_subsumed_manuscript_is_not_listed(site: FakeGitHub) -> None:
    assert f"openaimath:{VP_VNP}" not in site.fetch().listed


def test_a_first_run_finds_manuscripts_withdrawn_before_it(site: FakeGitHub) -> None:
    site.readmes[VP_VNP] = site.readmes[WITHDRAWAL]
    found = records(site.fetch())
    assert found[VP_VNP].status == "withdrawn"
    assert found[VP_VNP].published_at == NOV_24
    assert found[VP_VNP].withdrawn_at == NOV_25
    assert found[VP_VNP].subfield == "Theoretical computer science"


def test_nothing_new_reads_no_history(site: FakeGitHub) -> None:
    first = site.fetch()
    before = len(site.requests)
    again = site.fetch(first.listed)
    assert again.changed == []
    assert again.listed == first.listed
    # The newest commit, the list and the overview.
    assert len(site.requests) - before == 3


def test_a_new_version_keeps_its_record_and_date(site: FakeGitHub) -> None:
    first = site.fetch()
    site.readmes[MILNE_NEXT] = site.readmes[MILNE_NOW].replace(MILNE_FIRST, MILNE_NOW)
    site.release(site.commits[-1][2].replace(MILNE_NOW, MILNE_NEXT))
    again = site.fetch(first.listed)
    changed = records(again)
    assert list(changed) == [MILNE_FIRST]
    assert changed[MILNE_FIRST].url.endswith(MILNE_NEXT)
    assert changed[MILNE_FIRST].published_at == NOV_24
    assert len(again.listed) == 15


def test_a_withdrawn_manuscript_is_kept_as_withdrawn(site: FakeGitHub) -> None:
    first = site.fetch()
    site.readmes[SELMER] = site.readmes[WITHDRAWAL]
    contents = site.commits[-1][2]
    site.release("\n".join(line for line in contents.split("\n") if SELMER not in line))
    again = site.fetch(first.listed)
    changed = records(again)
    assert list(changed) == [SELMER]
    assert changed[SELMER].status == "withdrawn"
    assert changed[SELMER].withdrawn_at == DEC_20
    assert changed[SELMER].published_at == NOV_24
    assert f"openaimath:{SELMER}" in again.listed


def test_a_manuscript_that_leaves_the_list_is_removed(site: FakeGitHub) -> None:
    first = site.fetch()
    contents = site.commits[-1][2]
    site.release("\n".join(line for line in contents.split("\n") if SELMER not in line))
    again = site.fetch(first.listed)
    assert again.changed == []
    assert f"openaimath:{SELMER}" not in again.listed
    assert len(again.listed) == 14


def test_a_manuscript_whose_folder_is_deleted_is_removed(site: FakeGitHub) -> None:
    first = site.fetch()
    line = next(x for x in site.commits[-1][2].splitlines() if SUNFLOWERS in x)
    site.release(site.commits[-1][2].replace(line, ""))
    site.deleted = {SUNFLOWERS}
    gone = site.fetch(first.listed)
    assert set(first.listed) - set(gone.listed) == {f"openaimath:{SUNFLOWERS}"}
    assert gone.changed == []


def test_a_first_run_ignores_manuscripts_deleted_before_it(site: FakeGitHub) -> None:
    site.deleted = {VP_VNP}
    assert f"openaimath:{VP_VNP}" not in site.fetch().listed


def test_a_new_version_is_followed_when_the_previous_folder_is_deleted(site: FakeGitHub) -> None:
    site.deleted = {MILNE_FIRST}
    milne = records(site.fetch())[MILNE_FIRST]
    assert milne.published_at == NOV_24


def test_a_listed_manuscript_must_have_a_readme(site: FakeGitHub) -> None:
    site.deleted = {SUNFLOWERS}
    with pytest.raises(httpx.HTTPStatusError):
        site.fetch()


def test_no_contributors_are_counted(site: FakeGitHub) -> None:
    listing = site.fetch()
    assert listing.contributors is None
    assert listing.contributor_history == {}


def test_kept_text_is_only_the_listing(site: FakeGitHub) -> None:
    for raw in site.fetch().changed:
        assert set(json.loads(raw.text)) <= {
            "folder",
            "title",
            "family",
            "subject",
            "withdrawn",
            "ai",
        }


def test_inline_maths_is_written_for_the_site() -> None:
    assert openaimath._clean("Bounds for $`\\pi`$  and  more") == "Bounds for $\\pi$ and more"
