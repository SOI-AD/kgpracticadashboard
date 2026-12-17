import json

import pytest
from factories import make_outcome, make_snapshot

from kgdash.validate import InvalidSubmission, parse_submission


def test_fake_files_match_kgpractica_schemas():
    # If this fails, the factories drifted from the real schemas: fix the factories first.
    for project_finished in (None, False, True):
        assert parse_submission("outcome", json.dumps(make_outcome(2, project_finished=project_finished)))
    assert parse_submission("snapshot", json.dumps(make_snapshot(flagged=True)))


def test_missing_required_field_is_invalid():
    outcome = make_outcome(1)
    del outcome["checkpoints"]
    with pytest.raises(InvalidSubmission, match="outcome: does not match the schema"):
        parse_submission("outcome", json.dumps(outcome))


def test_not_json_is_invalid():
    with pytest.raises(InvalidSubmission, match="not valid JSON"):
        parse_submission("snapshot", "{oops")


def test_error_message_never_quotes_file_values():
    outcome = make_outcome(1)
    outcome["title"] = "SECRET-VALUE" * 50  # breaks maxLength 200
    with pytest.raises(InvalidSubmission) as error:
        parse_submission("outcome", json.dumps(outcome))
    assert "SECRET-VALUE" not in str(error.value)
