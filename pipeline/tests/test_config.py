from datetime import date
from pathlib import Path

import pytest

from pipeline.config import ConfigError, load_sources

VALID = """
example:
  name: Example
  adapter: example
  field: astronomy
  homepage: https://example.org
  repo: example/repo
  since: 2026-01-02
  enabled: true
  areas: >-
    Results by area,
    as sorted by Example.
"""


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "sources.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_repository_sources_file_is_valid() -> None:
    load_sources()


def test_comment_only_file_has_no_sources(tmp_path: Path) -> None:
    assert load_sources(write(tmp_path, "# nothing yet\n")) == {}


def test_valid_source_is_parsed(tmp_path: Path) -> None:
    source = load_sources(write(tmp_path, VALID))["example"]
    assert source.name == "Example"
    assert source.enabled is True
    assert source.since == date(2026, 1, 2)
    assert source.settings == {"repo": "example/repo"}
    assert source.areas == "Results by area, as sorted by Example."


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("  adapter: example\n", "", "missing 'adapter'"),
        ("enabled: true", "enabled: 'yes'", "'enabled' must be bool"),
        ("since: 2026-01-02", "since: last week", "'since' must be a date"),
    ],
)
def test_bad_source_is_rejected(tmp_path: Path, old: str, new: str, message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        load_sources(write(tmp_path, VALID.replace(old, new)))


def test_list_instead_of_mapping_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="expected a mapping"):
        load_sources(write(tmp_path, "- example\n"))
