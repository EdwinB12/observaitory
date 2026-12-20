"""Read a public GitHub repository at one fixed commit."""

import json
import os
import re
import subprocess
import tempfile
from datetime import UTC, datetime
from urllib.parse import quote

import httpx

from pipeline.http import USER_AGENT, get, post

API = "https://api.github.com"
SITE = "https://github.com"
# Trailer lines that credit someone or something with a commit.
_TRAILER = re.compile(
    r"^[^\w\n]*(co-authored-by|authored-by|assisted-by|agent-model|agent-platform|generated[- ]by|"
    r"generated with|made with)\b.*$",
    re.I | re.M,
)
# Links and e-mail addresses in trailers name no AI, and some name people.
_ADDRESS = re.compile(r"<[^>]*>|\(?https?://[^\s)]*\)?")
RAW = "https://raw.githubusercontent.com"
GRAPHQL = f"{API}/graphql"
PULLS_AT_ONCE = 50
_PULL = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)$")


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

    def folders(self, folder: str) -> dict[str, str]:
        """Return the folders directly in a folder, by name, with their git hashes."""
        tree = quote(f"{self.commit}:{folder}", safe="")
        listing = self._api(f"git/trees/{tree}")
        if listing["truncated"]:
            raise RuntimeError(f"{self.name}: GitHub cut the list of folders in {folder} short")
        return {entry["path"]: entry["sha"] for entry in listing["tree"] if entry["type"] == "tree"}

    def read(self, path: str, commit: str | None = None) -> str:
        """Return the text of a file."""
        url = f"{RAW}/{self.name}/{commit or self.commit}/{quote(path)}"
        return get(self._client, url).content.decode("utf-8", errors="replace")

    def added_by(self, folder: str) -> dict[str, str]:
        """Return, for each file ever added under a folder, the trailer lines of the oldest commit
        that added it, by path in the repository.

        Read from a clone without file contents: one fetch, and no API requests.
        """
        with tempfile.TemporaryDirectory() as clone:
            git = ["git", "-c", f"http.userAgent={USER_AGENT}"]
            subprocess.run(
                [*git, "clone", "--quiet", "--filter=blob:none", "--no-checkout"]
                + ["--single-branch", f"{SITE}/{self.name}.git", clone],
                check=True,
                timeout=600,
            )
            log = subprocess.run(
                [*git, "-C", clone, "log", "--diff-filter=A", "--format=%x00%B%x01"]
                + ["--name-only", self.commit, "--", folder],
                check=True,
                timeout=600,
                capture_output=True,
                text=True,
            ).stdout
        return added_by(log)

    def history(self, path: str) -> list[tuple[str, datetime]]:
        """Return the last 100 commits that changed a file, newest first, with their dates."""
        commits = self._api(f"commits?sha={self.commit}&per_page=100&path={quote(path)}")
        return [
            (c["sha"], datetime.fromisoformat(c["commit"]["committer"]["date"]).astimezone(UTC))
            for c in commits
        ]


def added_by(log: str) -> dict[str, str]:
    """Read `git log --diff-filter=A --format=%x00%B%x01 --name-only`: newest commit first."""
    added: dict[str, str] = {}
    for commit in reversed(log.split("\x00")[1:]):
        message, _, names = commit.partition("\x01")
        trailers = "\n".join(_ADDRESS.sub("", m[0]) for m in _TRAILER.finditer(message))
        for name in names.split("\n"):
            if name.strip():
                added.setdefault(name.strip(), trailers)
    return added


def pull_request_bodies(client: httpx.Client, urls: list[str]) -> dict[str, str]:
    """Return the description of each pull request, by its address, 50 to a query.

    GitHub's query API answers only with a token. A pull request that is gone, or an address that
    is not one, has an empty description. One that GitHub could not read this time is left out:
    the answer then has a `null` in its place, and the reason in a list of errors.
    """
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("reading pull requests needs GITHUB_TOKEN")
    headers = {"Authorization": f"Bearer {token}"}
    wanted = [(url, m) for url in dict.fromkeys(urls) if (m := _PULL.match(url))]
    bodies = {url: "" for url in urls if not _PULL.match(url)}
    for start in range(0, len(wanted), PULLS_AT_ONCE):
        batch = wanted[start : start + PULLS_AT_ONCE]
        fields = " ".join(
            f"p{i}: repository(owner: {json.dumps(m[1])}, name: {json.dumps(m[2])}) "
            f"{{ pullRequest(number: {m[3]}) {{ body }} }}"
            for i, (_, m) in enumerate(batch)
        )
        query = "{" + fields + "}"
        data = post(client, GRAPHQL, json={"query": query}, headers=headers).json()
        gone = {
            error["path"][0]
            for error in data.get("errors") or []
            if error.get("type") == "NOT_FOUND" and error.get("path")
        }
        for i, (url, _) in enumerate(batch):
            pull = ((data.get("data") or {}).get(f"p{i}") or {}).get("pullRequest")
            if pull is not None:
                bodies[url] = pull.get("body") or ""
            elif f"p{i}" in gone:
                bodies[url] = ""
    return bodies
