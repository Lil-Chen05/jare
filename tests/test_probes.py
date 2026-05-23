from jare.models import AtomicRequirement, Probe, Task
from jare.probes import build_probes, validate_tags

def seed_valid(): return ("abc", 1)
def mut_break(seed, rng):  s, n = seed; return (s, n + 100)
def mut_within(seed, rng): s, n = seed; return (s.upper(), n)

REQS = [AtomicRequirement("R1", "n bounded")]
authored = [Probe(("abc", 1), tag="R1", name="canon")]

def make_task():
    return Task(task_id="t", requirement="r", atomic_requirements=REQS, clauses={},
                gold=lambda *a: True, candidates=[], authored_probes=authored,
                seed_valid=seed_valid,
                mutators=[("R1", mut_break), (None, mut_within)],
                fuzz_n=10, seed=42)

def test_build_returns_authored_first_then_fuzz():
    probes = build_probes(make_task())
    assert probes[0].name == "canon"
    assert all(p.kind == "fuzz" for p in probes[1:])
    assert len(probes) == 1 + 10

def test_build_is_deterministic_under_seed():
    p1 = [p.inputs for p in build_probes(make_task())]
    p2 = [p.inputs for p in build_probes(make_task())]
    assert p1 == p2

def test_validate_tags_rejects_unknown_tag():
    bad = [Probe(("x",), tag="R99")]
    try:
        validate_tags(REQS, bad); assert False, "should have raised"
    except ValueError as e:
        assert "R99" in str(e)
