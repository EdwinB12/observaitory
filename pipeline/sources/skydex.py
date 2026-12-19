"""Skydex: astronomical findings kept as Markdown files on GitHub.

What is counted, and why, is in docs/sources/skydex.md.
"""

import json
import re
from collections.abc import Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any

import httpx
import yaml

from pipeline.config import Source
from pipeline.github import Repository
from pipeline.records import Record
from pipeline.sources.base import Listing, RawRecord

FINDINGS = "findings"
FOLLOW_UPS = "findings/followups"
TIMESTAMPS = "findings/_timestamps.json"
DOWNLOADS_AT_ONCE = 6


def fetch(
    source: Source, known: Mapping[str, str | None], client: httpx.Client, now: datetime
) -> Listing:
    """List every finding and follow-up, and download the new and changed ones."""
    repository = Repository(client, source.settings["repo"])
    files = {
        name.removesuffix(".md"): sha
        for name, sha in repository.files(FINDINGS).items()
        if name.endswith(".md") and not name.startswith("_")
    }
    for path, sha in repository.files(FOLLOW_UPS, recursive=True).items():
        # Follow-ups are <finding>/<id>.md. Deeper Markdown files belong to their code.
        if path.endswith(".md") and path.count("/") == 1 and "/_" not in path:
            files[path.removesuffix(".md")] = sha

    timestamps = json.loads(repository.read(TIMESTAMPS))
    published = {
        key: datetime.fromisoformat(entry["at"])
        for group in ("findings", "followups")
        for key, entry in timestamps[group].items()
    }

    listed: dict[str, str | None] = {}
    wanted: list[str] = []
    warnings: list[str] = []
    for source_id, sha in sorted(files.items()):
        record_id = f"{source.key}:{source_id}"
        if source_id in published:
            listed[record_id] = sha
            if known.get(record_id) != sha:
                wanted.append(source_id)
            continue
        # Skydex writes the timestamp just after publishing, so the next run will have it.
        warnings.append(f"{source_id}: no publication time yet, left for the next run")
        if record_id in known:
            listed[record_id] = known[record_id]

    def download(source_id: str) -> RawRecord:
        path = f"{FOLLOW_UPS if '/' in source_id else FINDINGS}/{source_id}.md"
        text = repository.read(path)
        withdrawn = _is_withdrawn(_header(text))
        return RawRecord(
            source_id=source_id,
            text=text,
            fingerprint=files[source_id],
            published_at=published[source_id],
            fetched_at=now,
            withdrawn_at=_withdrawal_date(repository, path) if withdrawn else None,
        )

    with ThreadPoolExecutor(DOWNLOADS_AT_ONCE) as pool:
        changed = list(pool.map(download, wanted))
    warnings += [
        f"{raw.source_id}: the header is malformed, read as far as possible"
        for raw in changed
        if not _read_header(raw.text)[1]
    ]
    return Listing(listed=listed, changed=changed, warnings=warnings)


def to_records(source: Source, raw: RawRecord) -> Iterator[Record]:
    """Turn one file into a record. Names and labels in the file are left behind."""
    header = _header(raw.text)
    finding, _, follow_up = raw.source_id.partition("/")
    batch = header.get("batch_count")
    yield Record(
        record_id=f"{source.key}:{raw.source_id}",
        source=source.key,
        source_id=raw.source_id,
        url=f"{source.homepage}/{finding}" + (f"#followup-{follow_up}" if follow_up else ""),
        title=_title(header) or raw.source_id,
        field=source.field,
        kind="follow_up" if follow_up else "result",
        parent_id=f"{source.key}:{finding}" if follow_up else None,
        batch_size=batch if type(batch) is int else None,
        identifiers=_identifiers(header.get("identifiers")),
        published_at=raw.published_at,
        fetched_at=raw.fetched_at,
        fingerprint=raw.fingerprint,
        status="withdrawn" if raw.withdrawn_at else "active",
        withdrawn_at=raw.withdrawn_at,
    )


_CLOSED = re.compile(r"---\s*\n(.*?)\n---\s*(?:\n|$)", re.DOTALL)
_OPEN = re.compile(r"---\s*\n(.*?)\n#", re.DOTALL)
_NEXT_FIELD = re.compile(r"\n(?=\w+:)")


def _read_header(text: str) -> tuple[dict[str, Any], bool]:
    """Return the YAML header, and whether it was well formed.

    Some files have the closing line stuck to the end of another one. The header then ends at the
    first heading, and is read field by field, leaving out the fields that cannot be read.
    """
    closed = _CLOSED.match(text)
    match = closed or _OPEN.match(text)
    if match is None:
        return {}, False
    try:
        header = yaml.load(match[1], Loader=yaml.CSafeLoader)
        if isinstance(header, dict):
            return header, closed is not None
    except yaml.YAMLError:
        pass
    fields: dict[str, Any] = {}
    for part in _NEXT_FIELD.split(match[1]):
        try:
            field = yaml.load(part, Loader=yaml.CSafeLoader)
        except yaml.YAMLError:
            continue
        if isinstance(field, dict):
            fields |= field
    return fields, False


def _header(text: str) -> dict[str, Any]:
    return _read_header(text)[0]


def _is_withdrawn(header: dict[str, Any]) -> bool:
    return header.get("withdrawn") is True or header.get("status") == "withdrawn"


def _withdrawal_date(repository: Repository, path: str) -> datetime:
    """Return the date of the oldest commit since which the file has been withdrawn."""
    commits = repository.history(path)
    withdrawn_at = commits[0][1]
    for commit, date in commits[1:]:
        if not _is_withdrawn(_header(repository.read(path, commit))):
            break
        withdrawn_at = date
    return withdrawn_at


def _title(header: dict[str, Any]) -> str | None:
    for key in ("name", "title", "short_description"):
        if header.get(key):
            return " ".join(str(header[key]).split())
    return None


def _identifiers(value: object) -> list[str]:
    """Return identifiers as the source wrote them: a list, or a mapping of catalogue to id."""
    if isinstance(value, dict):
        return [f"{key}: {entry}" for key, entry in value.items() if entry]
    if isinstance(value, list):
        found = [i for entry in value for i in (_identifiers(entry) or [str(entry)]) if entry]
        return list(dict.fromkeys(found))
    return []
