from jare import audit, load_task

def test_good_candidate_clean():
    a = audit(load_task("tasks.email_allowlist"), "good")
    assert a.diagnosis == "GOOD"
    assert a.violated_under == [] and a.violated_over == []

def test_under_candidate_localizes_correctly():
    a = audit(load_task("tasks.email_allowlist"), "under")
    assert a.diagnosis == "UNDER"
    assert "R1" in set(a.violated_under)

def test_over_candidate_detected():
    a = audit(load_task("tasks.email_allowlist"), "over")
    assert a.diagnosis == "OVER"
    assert a.violated_over
    assert "Alice@Example.COM" in repr(a.counterexamples)

def test_no_plus_aliases_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.email_allowlist"), "no_plus_aliases_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
