"""Turn validated student records into course totals. Pure functions: no network, no files.

Output holds counts only, never anything that identifies a student (ADR-0002).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta

ACTIVE_DAYS = 7  # "active" = sent work in the last 7 days; also the drop-off threshold
PROJECT_STEP = "project"  # drop-off bucket for students who passed every checkpoint but not the project


@dataclass(frozen=True)
class Student:
    outcome: dict
    snapshot: dict


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _percent(part: int, whole: int) -> int | None:
    return round(part * 100 / whole) if whole else None


def _stopped_at(student: Student) -> str:
    """The module a student stopped at: their first checkpoint not passed, else the project."""
    for checkpoint in student.outcome["checkpoints"]:
        if not checkpoint["passed"]:
            return checkpoint["module_id"]
    return PROJECT_STEP


def course_metrics(students: list[Student], joined: int, invalid: int, now: datetime) -> dict:
    """Totals for one course.

    joined: forks of the course (everyone who set it up). invalid: forks whose files failed checks.
    """
    active_since = now - timedelta(days=ACTIVE_DAYS)
    active = [s for s in students if _parse_time(s.snapshot["generated_at"]) >= active_since]
    active_ids = {id(s) for s in active}
    completed = [s for s in students if s.outcome["course_complete"]]

    # Module and skill titles, in course order as first seen (students may be on different versions).
    module_titles: dict[str, str] = {}
    skills: dict[str, dict] = {}
    checkpoints: dict[str, dict] = {}
    for student in students:
        for cp in student.outcome["checkpoints"]:
            module_titles.setdefault(cp["module_id"], cp["title"])
            row = checkpoints.setdefault(
                cp["module_id"], {"module_id": cp["module_id"], "title": cp["title"], "attempted": 0, "passed": 0}
            )
            if cp["best_percent"] is not None:
                row["attempted"] += 1
            if cp["passed"]:
                row["passed"] += 1
        for skill in student.outcome["skills"]:
            row = skills.setdefault(
                skill["id"],
                {"id": skill["id"], "title": skill["title"], "can_do": 0, "practising": 0, "not_started": 0},
            )
            row[skill["state"]] += 1
    for row in checkpoints.values():
        row["pass_rate"] = _percent(row["passed"], row["attempted"])

    modules_total = max((s.outcome["modules_total"] for s in students), default=0)
    done = Counter(min(s.outcome["modules_complete"], modules_total) for s in students)

    with_project = [s for s in students if s.outcome["project"] is not None]
    stalled = [s for s in students if id(s) not in active_ids and not s.outcome["course_complete"]]
    stops = Counter(_stopped_at(s) for s in stalled)
    drop_off = [
        {"module_id": key, "title": module_titles.get(key, "Project"), "students": stops[key]}
        for key in [*module_titles, PROJECT_STEP]
        if stops[key]
    ]

    return {
        "joined": joined,
        "started": len(students),
        "not_started": max(joined - len(students) - invalid, 0),
        "invalid": invalid,
        "active": len(active),
        "completed": len(completed),
        "modules_total": modules_total,
        "modules_done": [done[n] for n in range(modules_total + 1)],
        "projects": {
            "in_course": len(with_project),
            "finished": sum(1 for s in with_project if s.outcome["project"]["finished"]),
        },
        "skills": list(skills.values()),
        "checkpoints": list(checkpoints.values()),
        "drop_off": drop_off,
        "flagged": sum(1 for s in students if s.snapshot["integrity_flags"]),
    }


OVERALL_KEYS = ("joined", "started", "not_started", "invalid", "active", "completed", "flagged")


def overall_metrics(courses: list[dict]) -> dict:
    """Course totals added up. Students in two courses count once per course."""
    totals = {key: sum(course[key] for course in courses) for key in OVERALL_KEYS}
    totals["projects_finished"] = sum(course["projects"]["finished"] for course in courses)
    return totals
