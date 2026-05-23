from typing import Callable, Iterable
from .models import Probe, ProbeResult
from .spec_runner import run_predicate

def score_probe(candidate: Callable, gold: Callable, probe: Probe) -> ProbeResult:
    g = run_predicate(gold, probe.inputs)
    c = run_predicate(candidate, probe.inputs)
    if c is None or g is None:
        outcome = "error"
    elif c == g:
        outcome = "agree"
    elif c is True and g is False:
        outcome = "under"
    else:
        outcome = "over"
    return ProbeResult(probe=probe, gold_label=g, candidate_label=c, outcome=outcome)

def score_all(candidate: Callable, gold: Callable, probes: Iterable[Probe]) -> list[ProbeResult]:
    return [score_probe(candidate, gold, p) for p in probes]
