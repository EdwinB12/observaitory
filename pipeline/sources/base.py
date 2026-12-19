"""What every source adapter provides. See the adapter contract in CLAUDE.md."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

import httpx

from pipeline.config import Source
from pipeline.records import Record


@dataclass(frozen=True, kw_only=True)
class RawRecord:
    """The content of one new or changed record, as the source gives it."""

    source_id: str
    text: str
    fingerprint: str
    published_at: datetime
    fetched_at: datetime
    withdrawn_at: datetime | None = None


@dataclass(frozen=True, kw_only=True)
class Listing:
    """What is at the source now."""

    # Every record at the source, by record id, with its fingerprint.
    listed: dict[str, str | None]
    # Only the new and changed ones.
    changed: list[RawRecord]
    # Anything a person should look at.
    warnings: list[str] = field(default_factory=list)


class Adapter(Protocol):
    def fetch(
        self,
        source: Source,
        known: Mapping[str, str | None],
        client: httpx.Client,
        now: datetime,
    ) -> Listing: ...

    def to_records(self, source: Source, raw: RawRecord) -> Iterator[Record]: ...
