from jare import audit, load_task

def test_good_candidate_clean():
    a = audit(load_task("tasks.passwords"), "good")
    assert a.diagnosis == "GOOD"
    assert a.violated_under == [] and a.violated_over == []

def test_under_candidate_localizes_correctly():
    a = audit(load_task("tasks.passwords"), "under")
    assert a.diagnosis == "UNDER"
    assert set(a.violated_under) >= {"R2", "R3", "R5", "R6"}

def test_over_candidate_detected():
    a = audit(load_task("tasks.passwords"), "over")
    assert a.diagnosis == "OVER"
    assert a.violated_over
    assert "Abcdefgh 12!@" in repr(a.counterexamples)

def test_audit_raises_on_unknown_candidate():
    import pytest
    with pytest.raises(ValueError, match="Unknown candidate"):
        audit(load_task("tasks.passwords"), "nope")

def test_min_length_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.passwords"), "min_length_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
