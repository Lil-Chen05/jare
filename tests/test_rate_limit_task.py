from jare import audit, load_task

def test_good_candidate_clean():
    a = audit(load_task("tasks.rate_limit"), "good")
    assert a.diagnosis == "GOOD"
    assert a.violated_under == [] and a.violated_over == []

def test_under_candidate_localizes_correctly():
    a = audit(load_task("tasks.rate_limit"), "under")
    assert a.diagnosis == "UNDER"
    assert "R2" in set(a.violated_under)

def test_over_candidate_detected():
    a = audit(load_task("tasks.rate_limit"), "over")
    assert a.diagnosis == "OVER"
    assert a.violated_over
