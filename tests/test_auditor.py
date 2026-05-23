from jare.models import (AtomicRequirement, Probe, ProbeResult)
from jare.auditor import classify

R1 = AtomicRequirement("R1", "len >= 12")
R2 = AtomicRequirement("R2", "has upper")
RX = AtomicRequirement("RX", "should be strong", testable=False)

def _r(tag, outcome, inputs=(0,)):
    return ProbeResult(probe=Probe(inputs=inputs, tag=tag), gold_label=None,
                       candidate_label=None, outcome=outcome)

def test_good_when_all_agree():
    a = classify(task_id="t", candidate_name="c",
                 atomic_requirements=[R1, R2],
                 results=[_r("R1","agree"), _r("R2","agree"), _r(None,"agree")])
    assert a.diagnosis == "GOOD"
    assert a.violated_under == [] and a.violated_over == []

def test_under_only():
    a = classify("t","c",[R1,R2],
                 [_r("R1","agree"), _r("R2","under"), _r(None,"agree")])
    assert a.diagnosis == "UNDER" and a.violated_under == ["R2"]

def test_over_only():
    a = classify("t","c",[R1,R2],
                 [_r("R1","agree"), _r(None,"over")])
    assert a.diagnosis == "OVER" and "__untagged__" in a.violated_over

def test_mixed():
    a = classify("t","c",[R1,R2],
                 [_r("R1","under"), _r(None,"over")])
    assert a.diagnosis == "MIXED"

def test_unauditable_listed_but_does_not_affect_verdict():
    a = classify("t","c",[R1, RX],
                 [_r("R1","agree"), _r(None,"agree")])
    assert a.diagnosis == "GOOD"
    assert [r.id for r in a.unauditable] == ["RX"]

def test_counterexamples_limited_to_three_per_requirement():
    results = [_r("R2", "under", inputs=(i,)) for i in range(5)]
    a = classify("t","c",[R1,R2], results)
    assert len(a.counterexamples["R2"]) == 3
