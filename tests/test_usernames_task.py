from jare import audit, load_task

def test_good_candidate_clean():
    a = audit(load_task("tasks.usernames"), "good")
    assert a.diagnosis == "GOOD"
    assert a.violated_under == [] and a.violated_over == []

def test_under_candidate_localizes_correctly():
    a = audit(load_task("tasks.usernames"), "under")
    assert a.diagnosis == "UNDER"
    assert "R3" in set(a.violated_under)

def test_over_candidate_detected():
    a = audit(load_task("tasks.usernames"), "over")
    assert a.diagnosis == "OVER"
    assert a.violated_over
    assert "user_name" in repr(a.counterexamples)

def test_length_lower_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.usernames"), "length_lower_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
