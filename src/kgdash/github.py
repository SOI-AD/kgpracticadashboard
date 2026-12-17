"""Read-only access to GitHub: list a course's forks and fetch their submission files.

Only `submissions/outcome.json` and `submissions/snapshot.json` are read. The dashboard never
reads `submissions/student.json` (names and register numbers), see ADR-0002.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

API_URL = "https://api.github.com"
SUBMISSION_FILES = {
    "outcome": "submissions/outcome.json",
    "snapshot": "submissions/snapshot.json",
}
FORKS_PER_PAGE = 100  # GitHub's maximum page size
FORKS_PER_QUERY = 40  # forks fetched in one GraphQL call; keeps each query small

# A transport sends one request and returns (HTTP status, body). Tests pass a fake one.
Transport = Callable[[urllib.request.Request], tuple[int, bytes]]


@dataclass(frozen=True)
class Fork:
    owner: str
    name: str


class GitHubError(RuntimeError):
    """GitHub answered with an error we can't work around."""


def _urllib_transport(request: urllib.request.Request) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def build_query(batch: list[Fork]) -> tuple[str, dict[str, str]]:
    """One GraphQL query that reads the submission files of every fork in `batch`.

    Owner and repo names go in as variables, never pasted into the query text.
    """
    files = " ".join(
        f'{key}: object(expression: "HEAD:{path}") {{ ... on Blob {{ text }} }}'
        for key, path in SUBMISSION_FILES.items()
    )
    declarations: list[str] = []
    fields: list[str] = []
    variables: dict[str, str] = {}
    for index, fork in enumerate(batch):
        declarations.append(f"$o{index}: String!, $n{index}: String!")
        fields.append(f"f{index}: repository(owner: $o{index}, name: $n{index}) {{ {files} }}")
        variables[f"o{index}"] = fork.owner
        variables[f"n{index}"] = fork.name
    query = f"query({', '.join(declarations)}) {{ {' '.join(fields)} }}"
    return query, variables


class GitHubClient:
    def __init__(self, token: str, transport: Transport = _urllib_transport) -> None:
        if not token:
            raise ValueError("A GitHub token is required (set GITHUB_TOKEN).")
        self._token = token
        self._transport = transport

    def _call(self, method: str, url: str, payload: dict | None = None):
        body = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            url,
            data=body,
            method=method,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "kgpractica-dashboard",
            },
        )
        status, response = self._transport(request)
        if status >= 400:
            # URL path + GitHub's own reason only: query strings and request bodies stay out of logs.
            try:
                reason = str(json.loads(response).get("message", ""))[:200]
            except (ValueError, AttributeError):
                reason = ""
            detail = f": {reason}" if reason else ""
            raise GitHubError(f"{method} {url.split('?')[0]} failed with HTTP {status}{detail}")
        return json.loads(response)

    def list_forks(self, repo: str) -> list[Fork]:
        """Every direct fork of `repo` (e.g. "SOI-AD/oop-python-course")."""
        forks: list[Fork] = []
        page = 1
        while True:
            items = self._call(
                "GET", f"{API_URL}/repos/{repo}/forks?per_page={FORKS_PER_PAGE}&page={page}"
            )
            forks.extend(Fork(item["owner"]["login"], item["name"]) for item in items)
            if len(items) < FORKS_PER_PAGE:
                return forks
            page += 1

    def fetch_submissions(self, forks: list[Fork]) -> list[dict[str, str | None] | None]:
        """For each fork, in order: {"outcome": text, "snapshot": text}.

        A file that doesn't exist is None. A fork GitHub can't find any more is None.
        """
        results: list[dict[str, str | None] | None] = []
        for start in range(0, len(forks), FORKS_PER_QUERY):
            batch = forks[start : start + FORKS_PER_QUERY]
            query, variables = build_query(batch)
            reply = self._call("POST", f"{API_URL}/graphql", {"query": query, "variables": variables})
            data = reply.get("data")
            if data is None:
                # Partial errors (a deleted fork) still return data; no data means the whole call failed.
                message = (reply.get("errors") or [{}])[0].get("message", "no data")
                raise GitHubError(f"GraphQL query failed: {message}")
            for index in range(len(batch)):
                repo = data.get(f"f{index}")
                if repo is None:
                    results.append(None)
                    continue
                results.append({key: (repo.get(key) or {}).get("text") for key in SUBMISSION_FILES})
        return results
