"""Command line entry point: `python -m pipeline.run --all` or `--source <key>`."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from pipeline.config import SOURCES_FILE, ConfigError, load_sources


def main(argv: Sequence[str] | None = None, sources_file: Path = SOURCES_FILE) -> int:
    """Run the pipeline and return a process exit code."""
    parser = argparse.ArgumentParser(prog="pipeline.run", description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="run every enabled source")
    group.add_argument("--source", metavar="KEY", help="run one source from sources.yaml")
    args = parser.parse_args(argv)

    try:
        sources = load_sources(sources_file)
    except ConfigError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    if args.source is not None and args.source not in sources:
        print(f"error: unknown source '{args.source}'", file=sys.stderr)
        return 2

    if args.source is not None:
        selected = [sources[args.source]]
    else:
        selected = [source for source in sources.values() if source.enabled]

    if not selected:
        print("No enabled sources; nothing to do.")
        return 0

    # Fail loudly rather than report success for a source that was never fetched.
    for source in selected:
        print(f"error: {source.key}: no adapter '{source.adapter}' yet", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
