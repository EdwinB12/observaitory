"""openai/math: mathematics manuscripts from one lab, kept in a GitHub repository.

What is counted, and why, is in docs/sources/openaimath.md.
"""

import hashlib
import json
import re
from collections.abc import Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import quote

import httpx

from pipeline.ai_models import Reader
from pipeline.config import Source
from pipeline.github import Repository
from pipeline.records import Record
from pipeline.sources.base import Listing, RawRecord

CONTENTS = "CONTENTS.md"
OVERVIEW = "overview.tex"
PREPRINTS = "preprints"
DOWNLOADS_AT_ONCE = 6

# A family starts with its number in bold: **379. Title.**
_FAMILY = re.compile(r"\*\*(\d{3})\. ")
# A manuscript is a link to a PDF in its folder. Folder names can hold brackets: CAT(0).
_MANUSCRIPT = re.compile(r"\[([^\]]+)\]\(preprints/(.+?)/[^/]+?\.pdf\)")
_SUBJECT = re.compile(r"\\cataloguesection\{([^}]*)\}")
_ENTRY = re.compile(r"\\resultentry\{(\d+)\}")
_PREVIOUS = re.compile(r"\[previous version\]\(\.\./(.+?)/[^/]+?\.pdf\)")
_WITHDRAWN = re.compile(r"^#\s*\[?Withdrawal notice", re.IGNORECASE)


@dataclass(frozen=True)
class Manuscript:
    folder: str
    title: str
    family: str


@dataclass(frozen=True)
class Release:
    """What one commit of `CONTENTS.md` listed."""

    at: datetime
    listed: dict[str, Manuscript]


def fetch(
    source: Source, known: Mapping[str, str | None], client: httpx.Client, now: datetime
) -> Listing:
    """Read the list of manuscripts, and keep the new and changed ones."""
    repository = Repository(client, source.settings["repo"])
    # Every manuscript is by the same model, which the repository names once (spec.md §7.1).
    declared_ai = Reader().fields(source.settings.get("ai_models", []))
    listed_now = _manuscripts(repository.read(CONTENTS))
    subjects = _subjects(repository.read(OVERVIEW))

    # The fingerprint starts with the manuscript's current folder, so we can tell which record a
    # folder belongs to, and follow a record to its next version.
    record_of = {_folder(fp): key for key, fp in known.items() if fp}
    releases: list[Release] | None = None  # read only when something is new or gone

    def history() -> list[Release]:
        nonlocal releases
        if releases is None:
            releases = [
                Release(at, _manuscripts(repository.read(CONTENTS, sha)))
                for sha, at in reversed(repository.history(CONTENTS))
            ]
        return releases

    # A folder we do not know is a new manuscript or a new version: its README says which.
    new = [folder for folder in listed_now if folder not in record_of]
    with ThreadPoolExecutor(DOWNLOADS_AT_ONCE) as pool:
        chains = dict(zip(new, pool.map(lambda f: _versions(repository, f), new), strict=True))

    listed: dict[str, str | None] = {}
    changed: list[RawRecord] = []
    for manuscript in listed_now.values():
        subject = subjects.get(manuscript.family)
        content = _content(manuscript, subject) | {"ai": declared_ai}
        chain = chains.get(manuscript.folder)
        record_id = record_of.get(manuscript.folder)
        if record_id is None:
            assert chain is not None
            record_id = next(
                (record_of[f] for f in chain if f in record_of), f"{source.key}:{chain[-1]}"
            )
        fingerprint = f"{manuscript.folder}:{_hash(content)}"
        listed[record_id] = fingerprint
        if known.get(record_id) == fingerprint:
            continue
        first_id = record_id.split(":", 1)[1]
        changed.append(
            RawRecord(
                source_id=first_id,
                text=json.dumps(content, ensure_ascii=False),
                fingerprint=fingerprint,
                published_at=_first_listed(
                    history(), chain or _versions(repository, manuscript.folder), now
                ),
                fetched_at=now,
                subfield=subject,
            )
        )

    # A manuscript that left the list is removed, unless its README says it was withdrawn.
    gone = {key: _folder(fp) for key, fp in known.items() if fp and key not in listed}
    if not known:
        # A first run also looks for manuscripts withdrawn before it: listed once, now not.
        current = {f for chain in chains.values() for f in chain}
        for folder in {f for release in history() for f in release.listed} - current:
            gone[f"{source.key}:{_versions(repository, folder, listed=False)[-1]}"] = folder
    for record_id, folder in sorted(gone.items()):
        readme = _readme(repository, folder)
        if not _WITHDRAWN.match(readme.lstrip()):
            continue
        last = next(r.listed[folder] for r in reversed(history()) if folder in r.listed)
        content = _content(last, subjects.get(last.family)) | {
            "ai": declared_ai,
            "withdrawn": True,
        }
        fingerprint = f"{folder}:{_hash(content)}"
        listed[record_id] = fingerprint
        if known.get(record_id) != fingerprint:
            changed.append(
                RawRecord(
                    source_id=record_id.split(":", 1)[1],
                    text=json.dumps(content, ensure_ascii=False),
                    fingerprint=fingerprint,
                    published_at=_first_listed(history(), _versions(repository, folder), now),
                    fetched_at=now,
                    withdrawn_at=_left_list(history(), folder) or now,
                    subfield=content["subject"],
                )
            )
    return Listing(listed=listed, changed=changed)


def to_records(source: Source, raw: RawRecord) -> Iterator[Record]:
    """Turn one manuscript into a record."""
    content = json.loads(raw.text)
    yield Record(
        record_id=f"{source.key}:{raw.source_id}",
        source=source.key,
        source_id=raw.source_id,
        url=f"{source.homepage}/tree/main/{PREPRINTS}/{quote(content['folder'])}",
        title=content["title"],
        field=source.field,
        subfield=raw.subfield,
        kind="result",
        identifiers=[f"openai/math family: {content['family']}"],
        ai_models=content.get("ai", []),
        published_at=raw.published_at,
        fetched_at=raw.fetched_at,
        fingerprint=raw.fingerprint,
        status="withdrawn" if raw.withdrawn_at else "active",
        withdrawn_at=raw.withdrawn_at,
    )


def _manuscripts(contents: str) -> dict[str, Manuscript]:
    """Return the manuscripts listed in `CONTENTS.md`, by folder, with their family."""
    found: dict[str, Manuscript] = {}
    parts = _FAMILY.split(contents)[1:]
    for family, body in zip(parts[0::2], parts[1::2], strict=True):
        for title, folder in _MANUSCRIPT.findall(body):
            found.setdefault(folder, Manuscript(folder, _clean(title), family))
    return found


def _clean(title: str) -> str:
    """GitHub writes inline maths as $`…`$; the site reads $…$."""
    return " ".join(title.replace("$`", "$").replace("`$", "$").split())


def _subjects(overview: str) -> dict[str, str]:
    """Return the subject of each family, from the sections of the overview."""
    subjects: dict[str, str] = {}
    sections = list(_SUBJECT.finditer(overview))
    for i, section in enumerate(sections):
        end = sections[i + 1].start() if i + 1 < len(sections) else len(overview)
        for family in _ENTRY.findall(overview, section.end(), end):
            subjects[f"{int(family):03d}"] = section.group(1)
    return subjects


def _readme(repository: Repository, folder: str) -> str:
    """Return the README of a manuscript that may have left the repository: empty if it has."""
    try:
        return repository.read(f"{PREPRINTS}/{folder}/README.md")
    except httpx.HTTPStatusError as error:
        if error.response.status_code != 404:
            raise
        return ""


def _versions(repository: Repository, folder: str, *, listed: bool = True) -> list[str]:
    """Return a manuscript's folders, from this one back to its first version, or to the last
    that has not been deleted. A listed manuscript must have a README: without it, a new version
    would look like a new manuscript."""
    chain = [folder]
    readme = (
        repository.read(f"{PREPRINTS}/{folder}/README.md")
        if listed
        else _readme(repository, folder)
    )
    while (match := _PREVIOUS.search(readme)) and match.group(1) not in chain:
        chain.append(match.group(1))
        readme = _readme(repository, chain[-1])
    return chain


def _first_listed(releases: list[Release], folders: list[str], now: datetime) -> datetime:
    """Return when any version of a manuscript was first listed; now, if the commits read
    do not go back that far."""
    return next((r.at for r in releases if any(f in r.listed for f in folders)), now)


def _left_list(releases: list[Release], folder: str) -> datetime | None:
    """Return when a manuscript was last dropped from the list."""
    left = None
    for before, after in zip(releases, releases[1:], strict=False):
        if folder in before.listed and folder not in after.listed:
            left = after.at
    return left


def _content(manuscript: Manuscript, subject: str | None) -> dict[str, object]:
    return {
        "folder": manuscript.folder,
        "title": manuscript.title,
        "family": manuscript.family,
        "subject": subject,
    }


def _folder(fingerprint: str) -> str:
    return fingerprint.rsplit(":", 1)[0]


def _hash(content: Mapping[str, object]) -> str:
    text = json.dumps(content, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]
