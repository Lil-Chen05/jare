from jare import audit, load_task

def test_good_candidate_clean():
    a = audit(load_task("tasks.path_sanitizer"), "good")
    assert a.diagnosis == "GOOD"
    assert a.violated_under == [] and a.violated_over == []

def test_under_candidate_localizes_correctly():
    a = audit(load_task("tasks.path_sanitizer"), "under")
    assert a.diagnosis == "UNDER"
    assert "R1" in set(a.violated_under)

def test_over_candidate_detected():
    a = audit(load_task("tasks.path_sanitizer"), "over")
    assert a.diagnosis == "OVER"
    assert a.violated_over
    assert "~" in repr(a.counterexamples)

def test_backslash_unaware_under_candidate_localizes_to_R1():
    a = audit(load_task("tasks.path_sanitizer"), "backslash_unaware_under")
    assert a.diagnosis == "UNDER"
    assert "R1" in a.violated_under
    assert a.violated_over == []
