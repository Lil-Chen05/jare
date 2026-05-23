from jare.models import Probe
from jare.differential import score_probe, score_all

def gold(a, b): return a < b
def under_cand(a, b): return True
def over_cand(a, b): return False

def test_agree():
    r = score_probe(gold, gold, Probe(inputs=(1, 2)))
    assert r.outcome == "agree" and r.gold_label is True

def test_under_disagreement():
    r = score_probe(under_cand, gold, Probe(inputs=(2, 1)))
    assert r.outcome == "under"

def test_over_disagreement():
    r = score_probe(over_cand, gold, Probe(inputs=(1, 2)))
    assert r.outcome == "over"

def test_error_when_candidate_raises():
    def boom(*_): raise RuntimeError
    r = score_probe(boom, gold, Probe(inputs=(1, 2)))
    assert r.outcome == "error" and r.candidate_label is None

def test_score_all_returns_one_per_probe():
    probes = [Probe(inputs=(1, 2)), Probe(inputs=(2, 1))]
    results = score_all(under_cand, gold, probes)
    assert len(results) == 2
