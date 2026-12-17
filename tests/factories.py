"""Fake, schema-valid submission files. No real student data ever goes into this repo."""

from __future__ import annotations

import json
import uuid

MODULES = [("m1-basics", "Basics"), ("m2-data", "Data"), ("m3-classes", "Classes")]


def make_outcome(passed: int = 0, attempted: int | None = None, project_finished: bool | None = False) -> dict:
    """A student who passed the first `passed` checkpoints and tried the first `attempted`."""
    attempted = passed if attempted is None else attempted
    checkpoints = [
        {
            "module_id": module_id,
            "title": title,
            "best_percent": (90 if i < passed else 40) if i < attempted else None,
            "needed_percent": 70,
            "passed": i < passed,
        }
        for i, (module_id, title) in enumerate(MODULES)
    ]
    skills = [
        {
            "id": f"skill-{module_id}",
            "title": f"Use {title.lower()}",
            "state": "can_do" if i < passed else ("practising" if i < attempted else "not_started"),
            "modules": [{"module_id": module_id, "title": title, "done": i < passed}],
        }
        for i, (module_id, title) in enumerate(MODULES)
    ]
    project = (
        None
        if project_finished is None
        else {"id": "report", "title": "Class report", "steps_passed": 4 if project_finished else 1,
              "steps_total": 4, "finished": project_finished}
    )
    return {
        "content_id": "fake-course",
        "title": "Fake course",
        "outcome": "Write and explain a small program.",
        "skills": skills,
        "skills_can_do": passed,
        "checkpoints": checkpoints,
        "modules_complete": passed,
        "modules_total": len(MODULES),
        "project": project,
        "course_complete": passed == len(MODULES) and bool(project_finished),
    }


def make_snapshot(generated_at: str = "2026-12-17T10:00:00Z", flagged: bool = False) -> dict:
    flags = (
        [{"flag_uid": "f1", "kind": "external_modification_detected", "detected_at": generated_at,
          "window_start": generated_at, "window_end": generated_at, "voided_assessments": 0, "frozen_xp": 0}]
        if flagged
        else []
    )
    return {
        "snapshot_schema_version": "1.0",
        "snapshot_id": str(uuid.uuid4()),
        "installation_id": str(uuid.uuid4()),
        "app_version": "0.3.1",
        "content_id": "fake-course",
        "content_version": "1.0.0",
        "course_commit": "a" * 40,
        "generated_at": generated_at,
        "log_head_seq": 3,
        "log_head_hash": "b" * 64,
        "previous_snapshot_hash": None,
        "previous_commit": None,
        "summary": {"xp_total": 10, "modules": [], "achievements": []},
        "integrity_flags": flags,
        "sealed_count": 0,
        "sealed_head_sha256": None,
    }


def files(outcome: dict | None, snapshot: dict | None) -> dict[str, str | None]:
    """The raw texts the GitHub client returns for one fork."""
    return {
        "outcome": json.dumps(outcome) if outcome is not None else None,
        "snapshot": json.dumps(snapshot) if snapshot is not None else None,
    }
