import csv
from pathlib import Path
from . import audit, load_task

TASK_MODULES = [
    "tasks.passwords", "tasks.usernames", "tasks.email_allowlist",
    "tasks.url_allowlist", "tasks.path_sanitizer", "tasks.role_access",
    "tasks.token_expiry", "tasks.rate_limit", "tasks.session_timeout",
]

_DIAG_TO_EXPECTED = {"GOOD": "good", "UNDER": "under", "OVER": "over", "MIXED": "mixed"}

def _localized(result, cs) -> bool:
    """Did JARE pin down the exact set of violated requirements the planted defect names?"""
    if cs.expected_diagnosis == "good":
        return not result.violated_under and not result.violated_over
    if cs.expected_diagnosis == "under":
        return sorted(set(result.violated_under)) == sorted(set(cs.expected_violated))
    if cs.expected_diagnosis == "over":
        return sorted(set(result.violated_over)) == sorted(set(cs.expected_violated))
    # mixed: both sets must match.
    expected = set(cs.expected_violated)
    actual = set(result.violated_under) | set(result.violated_over)
    return actual == expected

def run_all(out_path: Path, baseline: bool) -> None:
    rows = []
    baseline_available = False
    baseline_judge = None
    if baseline:
        from .llm_client import baseline_judge as _bj, available
        if available():
            baseline_available = True
            baseline_judge = _bj

    for mp in TASK_MODULES:
        task = load_task(mp)
        for cs in task.candidates:
            result = audit(task, cs.name)
            jare_v = _DIAG_TO_EXPECTED[result.diagnosis]
            base_v, base_correct = "skipped", "n/a"
            if baseline_available:
                base = baseline_judge(task, cs)
                base_v = base.get("verdict", "error")
                base_correct = str(base_v == cs.expected_diagnosis)
            rows.append({
                "task": task.task_id,
                "candidate": cs.name,
                "expected": cs.expected_diagnosis,
                "jare_verdict": jare_v,
                "jare_violated": ";".join(sorted(set(result.violated_under) | set(result.violated_over))),
                "expected_violated": ";".join(cs.expected_violated),
                "jare_correct": str(jare_v == cs.expected_diagnosis),
                "jare_localized": str(_localized(result, cs)),
                "baseline_verdict": base_v,
                "baseline_correct": base_correct,
                "n_probes": result.n_probes,
            })

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    _print_summary(rows)

def _print_summary(rows: list[dict]) -> None:
    cats = ["good", "under", "over", "mixed"]
    print(f"{'Category':<14} | {'n':>3} | {'JARE correct':<14} | {'JARE localized':<15} | {'Baseline correct':<16}")
    print("-" * 78)
    for cat in cats:
        sub = [r for r in rows if r["expected"] == cat]
        if not sub:
            continue
        n = len(sub)
        jc = sum(1 for r in sub if r["jare_correct"] == "True")
        jl = sum(1 for r in sub if r["jare_localized"] == "True")
        bc_rows = [r for r in sub if r["baseline_correct"] not in ("n/a", "skipped")]
        bc = sum(1 for r in bc_rows if r["baseline_correct"] == "True")
        bc_str = f"{bc}/{len(bc_rows)}" if bc_rows else "skipped"
        print(f"{cat:<14} | {n:>3} | {jc}/{n:<12} | {jl}/{n:<13} | {bc_str:<16}")
