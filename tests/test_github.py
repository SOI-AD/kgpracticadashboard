import json
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlparse

import pytest
from factories import files, make_outcome, make_snapshot

from kgdash.build import collect_course
from kgdash.github import FORKS_PER_PAGE, Fork, GitHubClient, GitHubError, build_query


class FakeGitHub:
    """Answers like GitHub: fork pages for REST, repository objects for GraphQL."""

    def __init__(self, forks: list[Fork], contents: dict[str, dict | None], status: int = 200):
        self.forks, self.contents, self.status, self.calls = forks, contents, status, []

    def __call__(self, request):
        self.calls.append(request)
        if self.status >= 400:
            return self.status, b'{"message": "Bad credentials"}'
        if request.full_url.endswith("/graphql"):
            variables = json.loads(request.data)["variables"]
            data = {}
            for key in variables:
                if key.startswith("n"):
                    index = key[1:]
                    found = self.contents.get(variables[key])
                    data[f"f{index}"] = None if found is None else {
                        name: ({"text": text} if text is not None else None) for name, text in found.items()
                    }
            return 200, json.dumps({"data": data}).encode()
        page = int(parse_qs(urlparse(request.full_url).query)["page"][0])
        chunk = self.forks[(page - 1) * FORKS_PER_PAGE : page * FORKS_PER_PAGE]
        return 200, json.dumps([{"owner": {"login": f.owner}, "name": f.name} for f in chunk]).encode()


def test_query_uses_variables_not_pasted_names():
    query, variables = build_query([Fork("ana", 'evil") { x }'), Fork("bo", "b")])
    assert 'evil")' not in query
    assert variables == {"o0": "ana", "n0": 'evil") { x }', "o1": "bo", "n1": "b"}


def test_list_forks_follows_pages():
    forks = [Fork(f"user{i}", f"repo{i}") for i in range(FORKS_PER_PAGE + 5)]
    client = GitHubClient("token", FakeGitHub(forks, {}))
    assert client.list_forks("SOI-AD/course") == forks


def test_fetch_maps_missing_files_and_gone_forks():
    forks = [Fork("a", "has-both"), Fork("b", "nothing-yet"), Fork("c", "deleted")]
    contents = {"has-both": {"outcome": "{}", "snapshot": "{}"}, "nothing-yet": {"outcome": None, "snapshot": None}}
    client = GitHubClient("token", FakeGitHub(forks, contents))
    assert client.fetch_submissions(forks) == [
        {"outcome": "{}", "snapshot": "{}"},
        {"outcome": None, "snapshot": None},
        None,
    ]


def test_http_error_is_raised_without_query_string():
    client = GitHubClient("token", FakeGitHub([], {}, status=401))
    with pytest.raises(GitHubError, match=r"forks failed with HTTP 401: Bad credentials$"):
        client.list_forks("SOI-AD/course")


def test_token_is_required():
    with pytest.raises(ValueError):
        GitHubClient("")


def test_collect_course_end_to_end_with_fake_github():
    good = files(make_outcome(2), make_snapshot("2026-12-17T08:00:00Z"))
    broken = files(make_outcome(1), None)  # snapshot missing
    forks = [Fork("a", "good"), Fork("b", "broken"), Fork("c", "new")]
    contents = {"good": good, "broken": broken, "new": {"outcome": None, "snapshot": None}}
    client = GitHubClient("token", FakeGitHub(forks, contents))
    metrics, problems = collect_course(client, "SOI-AD/course", datetime(2026, 12, 17, 12, tzinfo=UTC))
    assert (metrics["joined"], metrics["started"], metrics["invalid"], metrics["not_started"]) == (3, 1, 1, 1)
    assert dict(problems) == {"incomplete: a submission file is missing": 1}
