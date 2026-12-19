"""The files of the OEIS strip (spec.md §8.4): the OEIS in blocks of 1,000 sequences, with how
many in each block have AI-assisted work, and the list of them, loaded when a block is chosen.
"""

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from datetime import date
from typing import Any

from pipeline import crossmatch
from pipeline.build import _published
from pipeline.config import Source
from pipeline.records import Record

BLOCK = 1000  # sequences in one block
PER_FILE = 10  # blocks in one blocks/<n>.json file


def sequences(record: Record) -> set[int]:
    """The OEIS sequences a record names, by A-number, in its identifiers or its title."""
    return {int(key[6:]) for _, key in crossmatch.keys(record) if key.startswith("oeis:a")}


def files(sources: Mapping[str, Source], records: Iterable[Record], end: date) -> dict[str, Any]:
    """`strip.json` and `blocks/<n>.json`, by path, for the active records up to `end`."""
    docs = [r for r in records if r.status == "active" and _published(r) <= end]
    keys = [key for key in sources if any(r.source == key for r in docs)]
    counts: dict[int, Counter[int]] = defaultdict(Counter)
    for record in docs:
        for n in sequences(record):
            counts[n][keys.index(record.source)] += 1

    def total(n: int) -> int:
        return sum(counts[n].values())

    blocks: dict[int, list[int]] = defaultdict(list)
    for n in counts:
        blocks[n // BLOCK].append(n)
    strip: list[list[Any]] = []
    lists: dict[str, dict[str, list[list[Any]]]] = defaultdict(dict)
    for b, ns in sorted(blocks.items()):
        ns.sort(key=lambda n: (-total(n), n))
        by_source = Counter(s for n in ns for s in counts[n])
        strip.append(
            [
                b,
                len(ns),
                sum(len(counts[n]) > 1 for n in ns),
                sum(map(total, ns)),
                sorted(([s, c] for s, c in by_source.items()), key=lambda x: (-x[1], x[0])),
                ns[0],
            ]
        )
        lists[f"blocks/{b // PER_FILE}.json"][str(b)] = [
            [n, sorted(([s, c] for s, c in counts[n].items()), key=lambda x: (-x[1], x[0]))]
            for n in ns
        ]
    return {
        "strip.json": {
            "until": end.isoformat(),
            "sources": [{"key": k, "name": sources[k].name} for k in keys],
            "block": BLOCK,
            "last": max(counts, default=0),
            "sequences": len(counts),
            "several": sum(len(c) > 1 for c in counts.values()),
            "blocks": strip,
        },
        **lists,
    }
