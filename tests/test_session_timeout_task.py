from jare import audit, load_task
from jare.models import UNTAGGED


def test_good_candidate_clean():
    a = audit(load_task("tasks.session_timeout"), "good")
    assert a.diagnosis == "GOOD"
    assert a.violated_under == [] and a.violated_over == []


def test_extended_window_under_localizes_to_R1():
    a = audit(load_task("tasks.session_timeout"), "extended_window_under")
    assert a.diagnosis == "UNDER"
    assert "R1" in a.violated_under
    assert a.violated_over == []


def test_case_insensitive_lockout_over_is_over_untagged():
    a = audit(load_task("tasks.session_timeout"), "case_insensitive_lockout_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
