"""Palomar: a registry of Lean formalizations, read through its public data service.

What is counted, and why, is in docs/sources/palomar.md.
"""

import hashlib
import json
import time
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
from datetime import UTC, date, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import httpx

from pipeline.config import Source
from pipeline.http import get
from pipeline.records import Record
from pipeline.sources.base import Listing, RawRecord

DATA = "https://data.palomar-registry.org"
PAUSE = 1.0  # seconds between requests
LISTINGS = 3  # tries at a complete list, as the registry can change while we read
# The group of an arXiv class, by the part before the dot. Anything else is "Other".
GROUPS = {
    "math": "Mathematics",
    "cs": "Computer science",
    "quant-ph": "Quantum physics",
    "math-ph": "Mathematical physics",
    "q-bio": "Quantitative biology",
    "q-fin": "Quantitative finance",
    "econ": "Economics",
    "stat": "Statistics",
    "nlin": "Nonlinear sciences",
    "gr-qc": "General relativity",
    "hep-th": "High energy physics",
    "physics": "Physics",
}
OTHER_GROUP = "Other"

sleep: Callable[[float], None] = time.sleep


class IncompleteList(RuntimeError):
    """The entries listed do not match the total the registry gives."""


def fetch(
    source: Source, known: Mapping[str, str | None], client: httpx.Client, now: datetime
) -> Listing:
    """List every entry, and keep the new and changed ones."""
    entries, owners = _complete_list(client)

    listed: dict[str, str | None] = {}
    changed: list[RawRecord] = []
    warnings: list[str] = []
    for entry in entries:
        if entry["status"] != "registered":
            warnings.append(f"{entry['id']}: unknown status '{entry['status']}', counted")
        fingerprint = _fingerprint(entry)
        record_id = f"{source.key}:{entry['id']}"
        listed[record_id] = fingerprint
        if known.get(record_id) == fingerprint:
            continue
        if entry.pop("abbreviated"):
            entry["title"] = _full_title(client, entry["id"], entry["version"])
        changed.append(
            RawRecord(
                source_id=entry["id"],
                text=json.dumps(entry, ensure_ascii=False),
                fingerprint=fingerprint,
                published_at=_registered(entry["id"]),
                fetched_at=now,
                subfield=_group(entry["arxiv"]),
            )
        )
    return Listing(
        listed=listed,
        changed=changed,
        contributors=len({owner for owner, _ in owners}),
        # Only a first run needs the past; every listing has what it takes.
        contributor_history={} if known else _contributor_history(owners, now),
        warnings=warnings,
    )


def to_records(source: Source, raw: RawRecord) -> Iterator[Record]:
    """Turn one entry into a record."""
    entry = json.loads(raw.text)
    yield Record(
        record_id=f"{source.key}:{raw.source_id}",
        source=source.key,
        source_id=raw.source_id,
        url=f"{source.homepage}/entry?id={raw.source_id}",
        title=" ".join(entry["title"].split()),
        field=source.field,
        subfield=raw.subfield,
        kind="result",
        identifiers=[f"arXiv class: {c}" for c in entry["arxiv"]]
        + [f"MSC: {c}" for c in entry["msc"]],
        published_at=raw.published_at,
        fetched_at=raw.fetched_at,
        fingerprint=raw.fingerprint,
    )


def _request(client: httpx.Client, path: str, **query: object) -> Any:  # noqa: ANN401
    url = f"{DATA}/{path}" + (f"?{urlencode(query)}" if query else "")
    try:
        return get(client, url).json()
    finally:
        sleep(PAUSE)


def _complete_list(client: httpx.Client) -> tuple[list[dict[str, Any]], list[tuple[str, date]]]:
    """List every entry, again if the registry changed while it was read."""
    for attempt in range(1, LISTINGS + 1):
        try:
            return _list_entries(client)
        except IncompleteList:
            if attempt == LISTINGS:
                raise
        except httpx.HTTPStatusError as error:
            # 409: the registry changed under the cursor, which must be dropped.
            if error.response.status_code != 409 or attempt == LISTINGS:
                raise
    raise AssertionError("unreachable")


def _list_entries(client: httpx.Client) -> tuple[list[dict[str, Any]], list[tuple[str, date]]]:
    """Return every entry, and the owner of each one's repository with its day.

    Only the fields we keep are returned. The owners are only used to count them; they never
    leave this module.
    """
    entries: list[dict[str, Any]] = []
    owners: list[tuple[str, date]] = []
    cursor = None
    while True:
        query: dict[str, object] = {"order": "registered"} | ({"cursor": cursor} if cursor else {})
        data = _request(client, "api/v1/results", **query)
        for entry in data["entries"]:
            classes = entry.get("classification") or {}
            entries.append(
                {
                    "id": entry["id"],
                    "version": entry["version"],
                    "status": entry["status"],
                    "title": entry["title"],
                    "arxiv": classes.get("arxiv") or [],
                    "msc": classes.get("msc2020") or [],
                    "abbreviated": bool(entry.get("abbreviated")),
                }
            )
            repository = (entry.get("source") or {}).get("repository")
            if repository:
                owners.append((repository.split("/")[0].lower(), _registered(entry["id"]).date()))
        if not data["next"]:
            break
        cursor = data["next"]
    total = data["totals"]["results"]
    # A list cut short would look like entries being removed, so it is read again instead.
    if len(entries) != total or len({e["id"] for e in entries}) != len(entries):
        raise IncompleteList(f"listed {len(entries)} entries, but Palomar reports {total}")
    return entries, owners


def _full_title(client: httpx.Client, entry_id: str, version: int) -> str:
    """The listing may shorten long fields; the entry's own record has them whole."""
    return str(_request(client, f"entries/{entry_id}-v{version}.json")["title"])


def _registered(entry_id: str) -> datetime:
    """The day of first registration is part of the id: PALOMAR-YYYY-MM-DD-NNNNNN."""
    return datetime.fromisoformat(entry_id.split("-", 1)[1][:10]).replace(tzinfo=UTC)


def _group(classes: list[str]) -> str | None:
    """Return the group of the first arXiv class, e.g. math.CA → Mathematics."""
    if not classes:
        return None
    return GROUPS.get(classes[0].split(".")[0], OTHER_GROUP)


def _contributor_history(owners: Iterable[tuple[str, date]], now: datetime) -> dict[date, int]:
    """Count the accounts owning a registered repository at the end of each day."""
    first_day: dict[str, date] = {}
    for owner, day in owners:
        first_day[owner] = min(day, first_day.get(owner, day))
    if not first_day:
        return {}
    new = Counter(first_day.values())
    history, total, day = {}, 0, min(new)
    while day <= now.astimezone(UTC).date():
        total += new[day]
        history[day] = total
        day += timedelta(days=1)
    return history


def _fingerprint(entry: Mapping[str, Any]) -> str:
    kept = {k: v for k, v in entry.items() if k != "abbreviated"}
    text = json.dumps(kept, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]
