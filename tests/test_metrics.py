from datetime import UTC, datetime

from factories import make_outcome, make_snapshot

from kgdash.metrics import Student, course_metrics, overall_metrics

NOW = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
RECENT = "2026-12-16T09:00:00Z"  # 1 day ago: active
OLD = "2026-12-01T09:00:00Z"  # 16 days ago: inactive


def student(passed, when=RECENT, attempted=None, project_finished=False, flagged=False):
    return Student(make_outcome(passed, attempted, project_finished), make_snapshot(when, flagged))


def test_counts_started_active_completed_and_not_started():
    students = [student(3, project_finished=True), student(1), student(0, when=OLD)]
    m = course_metrics(students, joined=5, invalid=1, now=NOW)
    assert (m["joined"], m["started"], m["invalid"], m["not_started"]) == (5, 3, 1, 1)
    assert m["active"] == 2
    assert m["completed"] == 1
    assert m["projects"] == {"in_course": 3, "finished": 1}


def test_modules_done_histogram_has_one_bar_per_count():
    m = course_metrics([student(0), student(2), student(2), student(3)], joined=4, invalid=0, now=NOW)
    assert m["modules_total"] == 3
    assert m["modules_done"] == [1, 0, 2, 1]


def test_checkpoint_pass_rate_uses_only_students_who_tried():
    # Module 1: 3 tried, 2 passed. Module 3: nobody tried.
    students = [student(1), student(1), student(0, attempted=1), student(0, attempted=0)]
    m = course_metrics(students, joined=4, invalid=0, now=NOW)
    first, _, third = m["checkpoints"]
    assert (first["attempted"], first["passed"], first["pass_rate"]) == (3, 2, 67)
    assert third["pass_rate"] is None


def test_skills_are_counted_by_state():
    m = course_metrics([student(1), student(0, attempted=1)], joined=2, invalid=0, now=NOW)
    first = m["skills"][0]
    assert (first["can_do"], first["practising"], first["not_started"]) == (1, 1, 0)


def test_drop_off_only_counts_inactive_unfinished_students():
    students = [
        student(1, when=OLD),  # stopped at module 2
        student(1, when=OLD),  # stopped at module 2
        student(3, when=OLD, project_finished=False),  # stopped at the project
        student(3, when=OLD, project_finished=True),  # finished: not a drop-off
        student(0, when=RECENT),  # still active: not a drop-off
    ]
    m = course_metrics(students, joined=5, invalid=0, now=NOW)
    assert m["drop_off"] == [
        {"module_id": "m2-data", "title": "Data", "students": 2},
        {"module_id": "project", "title": "Project", "students": 1},
    ]


def test_flagged_counts_students_with_integrity_flags():
    m = course_metrics([student(1, flagged=True), student(1)], joined=2, invalid=0, now=NOW)
    assert m["flagged"] == 1


def test_empty_course_does_not_crash():
    m = course_metrics([], joined=3, invalid=0, now=NOW)
    assert m["started"] == 0 and m["not_started"] == 3
    assert m["modules_done"] == [0] and m["checkpoints"] == [] and m["drop_off"] == []


def test_overall_adds_up_courses():
    a = course_metrics([student(3, project_finished=True)], joined=2, invalid=0, now=NOW)
    b = course_metrics([student(1)], joined=4, invalid=1, now=NOW)
    total = overall_metrics([a, b])
    assert total["joined"] == 6 and total["started"] == 2 and total["projects_finished"] == 1


def test_output_holds_no_student_identity():
    m = course_metrics([student(2)], joined=1, invalid=0, now=NOW)
    text = str(m)
    for key in ("register_number", "name", "installation_id", "snapshot_id"):
        assert key not in text
