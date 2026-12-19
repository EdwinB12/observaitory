"""Turns a run's summary into the body of its data PR, and says if it needs review.

`python -m pipeline.report SUMMARY BODY` writes BODY and prints `review=true` or
`review=false`, which `update.yml` reads. A source whose number of contributions dropped by
more than 10% holds the PR for the maintainer (spec §10).
"""

import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

DROP = 0.10


def dropped(entry: Mapping[str, Any]) -> bool:
    """Whether the number of contributions fell by more than 10% in this run."""
    before, after = entry["before"], entry["after"]
    return before > 0 and (before - after) / before > DROP


def needs_review(summary: Mapping[str, Mapping[str, Any]]) -> bool:
    return any(dropped(entry) for entry in summary.values())


def body(summary: Mapping[str, Mapping[str, Any]]) -> str:
    """A table of every source's status and number of contributions, for the PR description."""
    lines = [
        "Written by `update.yml`.",
        "",
        "| Source | Status | Contributions before | After | Change | Records changed |",
        "|---|---|--:|--:|--:|--:|",
    ]
    for entry in summary.values():
        status = "failed: " + str(entry["error"]).replace("|", "\\|") if entry["error"] else "ok"
        if dropped(entry):
            status += ", **dropped by more than 10%**"
        change = entry["after"] - entry["before"]
        lines.append(
            f"| {entry['name']} | {status} | {entry['before']:,} | {entry['after']:,} "
            f"| {change:+,} | {entry['changed']:,} |"
        )
    lines.append("")
    if needs_review(summary):
        lines.append("A source dropped by more than 10%, so this PR waits for the maintainer.")
    else:
        lines.append("This PR merges by itself once `CI` passes.")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("usage: python -m pipeline.report SUMMARY BODY", file=sys.stderr)
        return 2
    summary = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    Path(args[1]).write_text(body(summary), encoding="utf-8")
    print(f"review={'true' if needs_review(summary) else 'false'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
