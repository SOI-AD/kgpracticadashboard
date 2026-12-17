"""Build site/data.json: read every course's forks, validate, count, write totals.

Run: GITHUB_TOKEN=... uv run kgdash-build   (or: uv run --env-file .env kgdash-build)
Logs show counts only: fork names contain register numbers and must never be printed (ADR-0002).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from .github import GitHubClient
from .metrics import ACTIVE_DAYS, Student, course_metrics, overall_metrics
from .validate import InvalidSubmission, parse_submission


def collect_course(client: GitHubClient, repo: str, now: datetime) -> tuple[dict, Counter]:
    """Metrics for one course repo, plus a count of problem kinds (for the log)."""
    forks = client.list_forks(repo)
    entries = client.fetch_submissions(forks)
    students: list[Student] = []
    problems: Counter = Counter()
    for files in entries:
        if files is None or all(text is None for text in files.values()):
            continue  # forked, nothing sent yet
        try:
            if files["outcome"] is None or files["snapshot"] is None:
                raise InvalidSubmission("incomplete: a submission file is missing")
            students.append(
                Student(
                    outcome=parse_submission("outcome", files["outcome"]),
                    snapshot=parse_submission("snapshot", files["snapshot"]),
                )
            )
        except InvalidSubmission as error:
            problems[str(error)] += 1
    metrics = course_metrics(students, joined=len(forks), invalid=sum(problems.values()), now=now)
    return metrics, problems


def build(config: dict, client: GitHubClient, now: datetime) -> dict:
    courses = []
    for course in config["courses"]:
        metrics, problems = collect_course(client, course["repo"], now)
        print(
            f"{course['repo']}: {metrics['joined']} joined, {metrics['started']} started, "
            f"{metrics['invalid']} invalid {dict(problems) if problems else ''}".rstrip()
        )
        courses.append({"repo": course["repo"], "label": course["label"], **metrics})
    return {
        "generated_at": now.isoformat(timespec="seconds"),
        "active_days": ACTIVE_DAYS,
        "overall": overall_metrics(courses),
        "courses": courses,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--courses", type=Path, default=Path("courses.json"))
    parser.add_argument("--out", type=Path, default=Path("site/data.json"))
    args = parser.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        print("Set GITHUB_TOKEN (a read-only token) before running.", file=sys.stderr)
        return 2

    config = json.loads(args.courses.read_text(encoding="utf-8"))
    data = build(config, GitHubClient(token), datetime.now(UTC))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
