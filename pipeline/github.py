"""Read a public GitHub repository at one fixed commit."""

import os
from datetime import UTC, datetime
from urllib.parse import quote

import httpx

from pipeline.http import get

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"


class Repository:
    """Everything is read at the commit that was newest at the start, so it is consistent."""

    def __init__(self, client: httpx.Client, name: str) -> None:
        self._client = client
        self.name = name
        self.commit: str = self._api("commits/HEAD")["sha"]

    def _api(self, path: str):  # noqa: ANN202
        headers = {"Accept": "application/vnd.github+json"}
        # The token is for the API only; it is never sent to another host.
        if token := os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {token}"
        return get(self._client, f"{API}/repos/{self.name}/{path}", headers=headers).json()

    def files(self, folder: str, *, recursive: bool = False) -> dict[str, str]:
        """Return the files in a folder, by path inside it, with their git hashes."""
        tree = quote(f"{self.commit}:{folder}", safe="")
        listing = self._api(f"git/trees/{tree}" + ("?recursive=1" if recursive else ""))
        if listing["truncated"]:
            raise RuntimeError(f"{self.name}: GitHub cut the list of files in {folder} short")
        return {entry["path"]: entry["sha"] for entry in listing["tree"] if entry["type"] == "blob"}

    def read(self, path: str, commit: str | None = None) -> str:
        """Return the text of a file."""
        url = f"{RAW}/{self.name}/{commit or self.commit}/{quote(path)}"
        return get(self._client, url).content.decode("utf-8", errors="replace")

    def history(self, path: str) -> list[tuple[str, datetime]]:
        """Return the last 100 commits that changed a file, newest first, with their dates."""
        commits = self._api(f"commits?sha={self.commit}&per_page=100&path={quote(path)}")
        return [
            (c["sha"], datetime.fromisoformat(c["commit"]["committer"]["date"]).astimezone(UTC))
            for c in commits
        ]
