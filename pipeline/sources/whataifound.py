"""whataifound: a registry of notable AI-assisted results across the sciences, chosen by its
editors, read from its open data file.

What is counted, and why, is in docs/sources/whataifound.md.
"""

import hashlib
import json
import re
from collections.abc import Iterator, Mapping
from datetime import UTC, datetime
from typing import Any

import httpx

from pipeline.ai_models import Reader
from pipeline.config import Source
from pipeline.http import get
from pipeline.records import Record
from pipeline.sources.base import Listing, RawRecord

ENTRIES = "https://whataifound.org/data/entries.json"
# whataifound's fields, as our controlled list names them (spec.md §5.1).
FIELDS = {
    "mathematics": "mathematics",
    "computer-science": "computer_science",
    "medicine": "medicine",
    "biology": "biology",
    "physics": "physics",
    "materials": "materials_science",
    "archaeology": "archaeology",
    "chemistry": "chemistry",
    "astronomy": "astronomy",
    "neuroscience": "neuroscience",
}
# Links to sources we track: there, the entry's result is itself listed, so it is the same work.
# Links to arXiv or DOIs are not used, as an entry also links other people's papers about it.
_TRACKED = re.compile(r"hexagonmath\.org/|github\.com/openai/math/|palomar-registry\.org/", re.I)


def fetch(
    source: Source, known: Mapping[str, str | None], client: httpx.Client, now: datetime
) -> Listing:
    """Read every entry, and keep the new and changed ones."""
    entries = get(client, ENTRIES).json()
    reader = Reader()
    listed: dict[str, str | None] = {}
    changed: list[RawRecord] = []
    for entry in entries:
        kept = _kept(entry, reader)
        fingerprint = _hash(kept)
        record_id = f"{source.key}:{entry['id']}"
        listed[record_id] = fingerprint
        if known.get(record_id) == fingerprint:
            continue
        changed.append(
            RawRecord(
                source_id=entry["id"],
                text=json.dumps(kept, ensure_ascii=False),
                fingerprint=fingerprint,
                # Only the day is given: the entry counts from the start of it, in UTC.
                published_at=datetime.fromisoformat(entry["added"]).replace(tzinfo=UTC),
                fetched_at=now,
                subfield=kept["field"].replace("-", " ").capitalize() if kept["field"] else None,
            )
        )
    if len(listed) != len(entries):
        raise ValueError("whataifound lists the same entry twice")
    return Listing(listed=listed, changed=changed, unknown_ai=dict(reader.unknown))


def to_records(source: Source, raw: RawRecord) -> Iterator[Record]:
    """Turn one entry into a record. Its grades, people and notes were never kept."""
    entry = json.loads(raw.text)
    yield Record(
        record_id=f"{source.key}:{raw.source_id}",
        source=source.key,
        source_id=raw.source_id,
        url=f"https://whataifound.org/finding/{raw.source_id}",
        title=" ".join(entry["title"].split()),
        field=FIELDS.get(entry["field"] or "", source.field),
        subfield=raw.subfield,
        kind="result",
        identifiers=[f"original: {link}" for link in entry["links"]],
        ai_models=entry["ai"],
        published_at=raw.published_at,
        fetched_at=raw.fetched_at,
        fingerprint=raw.fingerprint,
    )


def _kept(entry: Mapping[str, Any], reader: Reader) -> dict[str, Any]:
    """The only fields we keep of an entry."""
    links = [s.get("url") or "" for s in entry.get("sources") or []]
    links += [r.get("url") or "" for r in entry.get("registrations") or []]
    return {
        "title": entry["title"],
        "field": entry.get("field"),
        "links": list(dict.fromkeys(link for link in links if _TRACKED.search(link))),
        "ai": reader.fields([entry.get("model")]),
    }


def _hash(kept: Mapping[str, Any]) -> str:
    text = json.dumps(kept, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]
