"""Load and check `sources.yaml`, the list of tracked sources."""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import yaml

SOURCES_FILE = Path(__file__).resolve().parent.parent / "sources.yaml"


class ConfigError(ValueError):
    """Raised when `sources.yaml` is malformed."""


@dataclass(frozen=True)
class Source:
    """One tracked source, as described in spec.md §5.3."""

    key: str
    name: str
    adapter: str
    field: str
    homepage: str
    enabled: bool
    since: date | None = None
    about: str | None = None
    counting: str | None = None
    licence: str | None = None
    areas: str | None = None
    ai: str | None = None
    # Its follow-ups are the steps of a proof, posted before it: the site calls them "steps".
    steps: bool = False
    # Where it explains that it also lists papers published elsewhere, if it does.
    imports: str | None = None
    settings: dict[str, Any] = field(default_factory=dict)


_REQUIRED: dict[str, type] = {
    "name": str,
    "adapter": str,
    "field": str,
    "homepage": str,
    "enabled": bool,
}

# Text for the source's page.
_OPTIONAL_TEXT = ("about", "counting", "licence", "areas", "ai", "imports")


def load_sources(path: Path = SOURCES_FILE) -> dict[str, Source]:
    """Return every source in `path`, keyed by its name in the file."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ConfigError(f"{path.name}: expected a mapping of sources")
    return {key: _parse_source(key, entry) for key, entry in raw.items()}


def _parse_source(key: object, entry: object) -> Source:
    if not isinstance(key, str):
        raise ConfigError(f"source key {key!r} must be text")
    if not isinstance(entry, dict):
        raise ConfigError(f"{key}: expected a mapping of settings")
    for name, expected in _REQUIRED.items():
        if name not in entry:
            raise ConfigError(f"{key}: missing '{name}'")
        if not isinstance(entry[name], expected):
            raise ConfigError(f"{key}: '{name}' must be {expected.__name__}")
    since = entry.get("since")
    # A YAML timestamp loads as datetime, which is a subclass of date.
    if since is not None and type(since) is not date:
        raise ConfigError(f"{key}: 'since' must be a date (YYYY-MM-DD)")
    for name in _OPTIONAL_TEXT:
        if not isinstance(entry.get(name, ""), str):
            raise ConfigError(f"{key}: '{name}' must be text")
    if not isinstance(entry.get("steps", False), bool):
        raise ConfigError(f"{key}: 'steps' must be bool")
    # Anything else (e.g. `repo`) is passed to the adapter untouched.
    ours = {*_REQUIRED, *_OPTIONAL_TEXT, "since", "steps"}
    settings = {k: v for k, v in entry.items() if k not in ours}
    return Source(
        key=key,
        since=since,
        steps=entry.get("steps", False),
        settings=settings,
        **{name: entry[name] for name in _REQUIRED},
        **{name: entry[name].strip() for name in _OPTIONAL_TEXT if name in entry},
    )
