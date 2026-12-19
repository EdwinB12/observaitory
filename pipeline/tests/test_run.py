from pathlib import Path

import pytest

from pipeline.run import main

SOURCE = """
example:
  name: Example
  adapter: example
  field: astronomy
  homepage: https://example.org
  enabled: {enabled}
"""


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "sources.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_all_skips_disabled_sources(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--all"], write(tmp_path, SOURCE.format(enabled="false"))) == 0
    assert "nothing to do" in capsys.readouterr().out


def test_unknown_source_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--source", "nope"], write(tmp_path, "")) == 2
    assert "unknown source 'nope'" in capsys.readouterr().err


def test_source_without_adapter_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--all"], write(tmp_path, SOURCE.format(enabled="true"))) == 1
    assert "no adapter 'example' yet" in capsys.readouterr().err


def test_bad_config_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--all"], write(tmp_path, "- example\n")) == 2
    assert "expected a mapping" in capsys.readouterr().err
