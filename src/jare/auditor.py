from .models import (AtomicRequirement, ProbeResult, RequirementCoverage,
                     SpecAudit, Diagnosis)

UNTAGGED = "__untagged__"
MAX_CTX_PER_REQ = 3

def classify(task_id: str, candidate_name: str,
             atomic_requirements: list[AtomicRequirement],
             results: list[ProbeResult]) -> SpecAudit:
    testable = [r for r in atomic_requirements if r.testable]
    unauditable = [r for r in atomic_requirements if not r.testable]

    coverage_rows: list[RequirementCoverage] = []
    violated_under: list[str] = []
    violated_over: list[str] = []
    counterexamples: dict[str, list[ProbeResult]] = {}

    for r in testable:
        tagged = [pr for pr in results if pr.probe.tag == r.id]
        n_under = sum(1 for pr in tagged if pr.outcome == "under")
        n_over = sum(1 for pr in tagged if pr.outcome == "over")
        n_agree = sum(1 for pr in tagged if pr.outcome == "agree")
        if n_under and n_over:
            status = "mixed"
            violated_under.append(r.id)
            violated_over.append(r.id)
        elif n_under:
            status = "under"; violated_under.append(r.id)
        elif n_over:
            status = "over"; violated_over.append(r.id)
        else:
            status = "covered"
        coverage_rows.append(RequirementCoverage(
            req_id=r.id, text=r.text, n_tagged=len(tagged),
            n_agree=n_agree, n_under=n_under, n_over=n_over, status=status))
        bad = [pr for pr in tagged if pr.outcome in ("under","over","error")]
        if bad:
            counterexamples[r.id] = bad[:MAX_CTX_PER_REQ]

    untagged = [pr for pr in results if pr.probe.tag is None]
    u_under = sum(1 for pr in untagged if pr.outcome == "under")
    u_over = sum(1 for pr in untagged if pr.outcome == "over")
    if u_under: violated_under.append(UNTAGGED)
    if u_over: violated_over.append(UNTAGGED)
    if u_over:
        counterexamples[UNTAGGED] = [pr for pr in untagged if pr.outcome == "over"][:MAX_CTX_PER_REQ]
    elif u_under:
        counterexamples[UNTAGGED] = [pr for pr in untagged if pr.outcome == "under"][:MAX_CTX_PER_REQ]

    has_under = bool(violated_under)
    has_over = bool(violated_over)
    diagnosis: Diagnosis = (
        "GOOD" if not has_under and not has_over
        else "MIXED" if has_under and has_over
        else "UNDER" if has_under
        else "OVER"
    )

    n_probes = len(results)
    n_authored = sum(1 for pr in results if pr.probe.kind == "authored")
    n_fuzz = n_probes - n_authored
    n_agree_total = sum(1 for pr in results if pr.outcome == "agree")
    n_errors = sum(1 for pr in results if pr.outcome == "error")
    rate = n_agree_total / n_probes if n_probes else 1.0

    return SpecAudit(
        task_id=task_id, candidate_name=candidate_name,
        diagnosis=diagnosis, violated_under=violated_under, violated_over=violated_over,
        coverage=coverage_rows, counterexamples=counterexamples,
        n_probes=n_probes, n_authored=n_authored, n_fuzz=n_fuzz,
        agreement_rate=rate, runtime_errors=n_errors,
        unauditable=unauditable, repair_text=None)
