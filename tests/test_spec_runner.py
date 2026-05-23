from jare.spec_runner import run_predicate

def test_run_predicate_true():
    assert run_predicate(lambda a, b: a < b, (1, 2)) is True

def test_run_predicate_false():
    assert run_predicate(lambda a, b: a < b, (2, 1)) is False

def test_run_predicate_catches_exception():
    def boom(*_): raise ValueError("nope")
    assert run_predicate(boom, (1,)) is None

def test_run_predicate_coerces_truthy_to_bool():
    assert run_predicate(lambda: "yes", ()) is True
    assert run_predicate(lambda: 0, ()) is False
