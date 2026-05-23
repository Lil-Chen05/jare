from jare.models import (
    AtomicRequirement, Probe, CandidateSpec, Task,
    ProbeResult, RequirementCoverage, SpecAudit,
)

def test_atomic_requirement_defaults():
    r = AtomicRequirement(id="R1", text="length >= 12")
    assert r.testable is True

def test_probe_default_kind():
    p = Probe(inputs=("x", "y"), tag="R1", name="t")
    assert p.kind == "authored"

def test_candidate_spec_holds_callable():
    cs = CandidateSpec(name="good", predicate=lambda a, b: True,
                       expected_diagnosis="good", expected_violated=[])
    assert cs.predicate("a", "b") is True

def test_task_defaults():
    t = Task(task_id="t", requirement="r", atomic_requirements=[],
             clauses={}, gold=lambda: True, candidates=[],
             authored_probes=[], seed_valid=lambda: (), mutators=[])
    assert t.fuzz_n == 200 and t.seed == 0

def test_spec_audit_fields():
    audit = SpecAudit(task_id="t", candidate_name="c", diagnosis="GOOD",
                      violated_under=[], violated_over=[],
                      coverage=[], counterexamples={},
                      n_probes=0, n_authored=0, n_fuzz=0,
                      agreement_rate=1.0, runtime_errors=0,
                      unauditable=[], repair_text=None)
    assert audit.diagnosis == "GOOD"
