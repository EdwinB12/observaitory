"""Match records across sources by exact identifier (spec.md §6).

Two kinds of match are kept apart. A *work* is one piece of work listed on several sources,
such as a Hexagon work that aiXiv imported. A *problem* is one problem that several
contributions address, such as Erdős problem 548. Each key a record yields carries one of
these roles, and records are matched only on keys of the same role.
"""

import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Literal

import polars as pl

from pipeline.records import Record

Role = Literal["work", "problem"]

# The namespace of each source's own ids, where it differs from the source's key (§6.1).
_OWN_NAMESPACE = {"hexagon": "hex"}

# Sources where an arXiv id names the paper a problem was taken from, not the work itself.
_ARXIV_IS_PROBLEM = {"lefttosolve"}

_OEIS = re.compile(r"\bA(\d{6})\b")
# Only after "problem" or "#", so that years and names such as Erdős–Szekeres are not read.
_ERDOS = re.compile(r"Erd[őo]s\s+(?:problems?\s*#?|#)\s*(\d+)\b", re.I)
_ARXIV = re.compile(r"(?<![\d.])(\d{4}\.\d{4,5})(?:v\d+)?(?!\d)")

# Links to an original, as aiXiv gives them: (pattern, namespace).
_ORIGINALS = (
    (re.compile(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", re.I), "arxiv"),
    (re.compile(r"hexagonmath\.org/(?:abs/|pdf/)?(\d{4}\.\d{4,5})", re.I), "hex"),
    (re.compile(r"palomar-registry\.org/entry(?:\.html)?\?id=(PALOMAR-[\d-]+)", re.I), "palomar"),
    (
        re.compile(r"github\.com/openai/math/(?:tree|blob)/[^/]+/preprints/([^/?#]+)", re.I),
        "openaimath",
    ),
    (re.compile(r"(?:doi\.org/|^)(10\.\d{4,9}/[^\s?#]+)", re.I), "doi"),
    (re.compile(r"zenodo\.org/records?/(\d+)", re.I), "zenodo"),
)

# Identifiers that name a problem, as the adapters label them.
_PROBLEM_LABELS = {
    "oeis": "oeis",
    "erdős problem": "erdos",
    "erdos problem": "erdos",
    "mathoverflow": "mathoverflow",
    "mathematics stack exchange": "mse",
}

_LABEL_NAMES = {
    "oeis": "OEIS",
    "erdos": "Erdős problem",
    "arxiv": "arXiv",
    "mathoverflow": "MathOverflow",
    "mse": "Mathematics Stack Exchange",
    "doi": "DOI",
}


def _key(namespace: str, value: str) -> str:
    return f"{namespace}:{value.strip().lower()}"


def _original(link: str) -> str | None:
    """Return the work key of a link to an original, if it is one we can read."""
    for pattern, namespace in _ORIGINALS:
        if match := pattern.search(link):
            if namespace == "zenodo":
                return _key("doi", f"10.5281/zenodo.{match.group(1)}")
            return _key(namespace, match.group(1))
    return None


def _own_key(record: Record) -> str:
    """Return the work key of a record's own id at its source."""
    return _key(_OWN_NAMESPACE.get(record.source, record.source), record.source_id)


def keys(record: Record) -> set[tuple[Role, str]]:
    """Return the canonical keys a record yields, each with its role (spec.md §6.1)."""
    found: set[tuple[Role, str]] = set()
    found.add(("work", _own_key(record)))
    for identifier in record.identifiers:
        label, _, value = identifier.partition(":")
        label, value = label.strip().lower(), value.strip()
        if not value:
            continue
        if label == "original":
            if key := _original(value):
                found.add(("work", key))
        elif label == "arxiv" and (match := _ARXIV.search(value)):
            role: Role = "problem" if record.source in _ARXIV_IS_PROBLEM else "work"
            found.add((role, _key("arxiv", match.group(1))))
        elif label == "doi":
            found.add(("work", _key("doi", value)))
        elif label in _PROBLEM_LABELS:
            number = _OEIS.search(value) if label == "oeis" else re.search(r"\d+", value)
            if number:
                text = f"a{number.group(1)}" if label == "oeis" else str(int(number.group(0)))
                found.add(("problem", _key(_PROBLEM_LABELS[label], text)))
    for match in _OEIS.finditer(record.title):
        found.add(("problem", _key("oeis", f"a{match.group(1)}")))
    for match in _ERDOS.finditer(record.title):
        found.add(("problem", _key("erdos", str(int(match.group(1))))))
    return found


@dataclass(frozen=True)
class Entity:
    """One work or one problem found on two or more sources (spec.md §5.2)."""

    kind: Role
    key: str
    aliases: list[str]
    label: str
    field: str
    record_ids: list[str]
    first_record_id: str
    match_rules: list[str]


def _when(record: Record) -> datetime:
    return record.published_at or record.fetched_at


def _label(kind: Role, key: str, first: Record) -> str:
    if kind == "work":
        return first.title
    namespace, _, value = key.partition(":")
    value = value.upper() if namespace == "oeis" else value
    return f"{_LABEL_NAMES.get(namespace, namespace)} {value}"


# A work is named by its original: the source's own id comes before a shared paper id.
_WORK_ORDER = (
    "hex",
    "palomar",
    "openaimath",
    "clawrxiv",
    "clawxiv",
    "skydex",
    "doi",
    "arxiv",
    "aixiv",
)


def _work_key(key: str) -> tuple[int, str]:
    namespace = key.split(":")[0]
    order = _WORK_ORDER.index(namespace) if namespace in _WORK_ORDER else len(_WORK_ORDER)
    return order, key


def _entity(kind: Role, key: str, aliases: set[str], members: list[Record]) -> Entity:
    members = sorted(members, key=lambda r: (_when(r), r.record_id))
    first = members[0]
    shared = {key, *aliases}
    return Entity(
        kind=kind,
        key=key,
        aliases=sorted(aliases),
        label=_label(kind, key, first),
        field=first.field,
        record_ids=[r.record_id for r in members],
        first_record_id=first.record_id,
        match_rules=[
            "exact:"
            + ",".join(
                sorted({k.split(":")[0] for role, k in keys(r) if role == kind and k in shared})
            )
            for r in members
        ],
    )


def _works(results: list[Record]) -> Iterable[Entity]:
    """Copies of one work: records joined through any shared work key, as one group."""
    holders: dict[str, list[str]] = defaultdict(list)
    for record in results:
        for role, key in keys(record):
            if role == "work":
                holders[key].append(record.record_id)
    parent = {r.record_id: r.record_id for r in results}

    def find(rid: str) -> str:
        while parent[rid] != rid:
            parent[rid] = parent[parent[rid]]
            rid = parent[rid]
        return rid

    for ids in holders.values():
        for other in ids[1:]:
            parent[find(other)] = find(ids[0])
    groups: dict[str, list[str]] = defaultdict(list)
    for rid in parent:
        groups[find(rid)].append(rid)
    shared_by: dict[str, set[str]] = defaultdict(set)
    for key, ids in holders.items():
        if len(ids) > 1:
            shared_by[find(ids[0])].add(key)
    by_id = {r.record_id: r for r in results}
    for root, ids in groups.items():
        members = [by_id[rid] for rid in ids]
        if len({r.source for r in members}) < 2:
            continue
        # Named by the original's own id when there is one, such as `hex:…` for a Hexagon work.
        own = {k for r in members for role, k in keys(r) if role == "work" and k == _own_key(r)}
        primary = min(shared_by[root] | own, key=_work_key)
        yield _entity("work", primary, shared_by[root] - {primary}, members)


def _problems(results: list[Record]) -> Iterable[Entity]:
    """One problem per key. A record naming several problems belongs to each of them, so
    distinct problems are never chained together."""
    holders: dict[str, list[Record]] = defaultdict(list)
    for record in results:
        for role, key in keys(record):
            if role == "problem":
                holders[key].append(record)
    for key, members in holders.items():
        if len({r.source for r in members}) >= 2:
            yield _entity("problem", key, set(), members)


def match(records: Iterable[Record]) -> list[Entity]:
    """Return the works and problems found on two or more sources: the crossmatches.

    Only active results are matched.
    """
    results = [r for r in records if r.kind == "result" and r.status == "active"]
    entities = [*_works(results), *_problems(results)]
    return sorted(entities, key=lambda e: (e.kind, e.key))


def to_frame(entities: Iterable[Entity]) -> pl.DataFrame:
    """Return the registry as a table (spec.md §5.3)."""
    rows = [asdict(entity) for entity in entities]
    schema = {
        "kind": pl.String,
        "key": pl.String,
        "aliases": pl.List(pl.String),
        "label": pl.String,
        "field": pl.String,
        "record_ids": pl.List(pl.String),
        "first_record_id": pl.String,
        "match_rules": pl.List(pl.String),
    }
    return pl.DataFrame(rows, schema=schema)
