import ast
import math
import re
from collections.abc import Callable

from .auditor import classify
from .models import AtomicRequirement, LabeledProbe, Probe, ProbeResult, SpecAudit
from .spec_runner import run_predicate


_SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "float": float,
    "int": int,
    "isinstance": isinstance,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "set": set,
    "str": str,
    "sum": sum,
    "tuple": tuple,
}


def load_lambda_spec(spec_source: str) -> Callable[..., object]:
    """Load the demo CLI's inline predicate. This executes user-provided code."""
    parsed = ast.parse(spec_source, mode="eval")
    if not isinstance(parsed.body, ast.Lambda):
        raise ValueError("--spec must be a Python lambda expression.")
    pred = eval(  # noqa: S307 - JARE intentionally executes user-supplied specs.
        compile(parsed, "<jare audit-spec --spec>", "eval"),
        {"__builtins__": _SAFE_BUILTINS, "math": math, "re": re},
        {},
    )
    if not callable(pred):
        raise ValueError("--spec did not evaluate to a callable predicate.")
    return pred


def score_confirmed_probe(candidate: Callable[..., object],
                          labeled: LabeledProbe) -> ProbeResult:
    probe = Probe(
        inputs=tuple(labeled.inputs),
        tag="R1",
        name=labeled.name,
        kind="authored",
    )
    candidate_label = run_predicate(candidate, probe.inputs)
    intended_label = bool(labeled.intended_label)
    if candidate_label is None:
        outcome = "error"
    elif candidate_label == intended_label:
        outcome = "agree"
    elif candidate_label is True and intended_label is False:
        outcome = "under"
    else:
        outcome = "over"
    return ProbeResult(
        probe=probe,
        gold_label=intended_label,
        candidate_label=candidate_label,
        outcome=outcome,
    )


def audit_confirmed_labels(requirement: str,
                           candidate_name: str,
                           candidate: Callable[..., object],
                           probes: list[LabeledProbe]) -> SpecAudit:
    results = [score_confirmed_probe(candidate, p) for p in probes]
    atomic = [AtomicRequirement(id="R1", text=requirement)]
    return classify("no_gold", candidate_name, atomic, results)
