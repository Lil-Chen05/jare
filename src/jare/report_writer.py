from datetime import datetime
from .models import SpecAudit, UNTAGGED, DIAGNOSIS_TEXT

def _fmt_inputs(inputs: tuple) -> str:
    return ", ".join(repr(x) for x in inputs)

HUMAN_CONFIRMED_LLM_LABEL_NOTE = (
    "Labels in this report were proposed by an LLM and confirmed by a human (you), "
    "not by a trusted oracle. The classification depends on the labels you confirmed."
)

def render(audit: SpecAudit, requirement: str, *,
           reproducible: bool = False,
           engine_version: str | None = None,
           label_source: str = "gold") -> str:
    out: list[str] = []
    w = out.append

    w(f"# Spec Audit Report — {audit.task_id} / {audit.candidate_name}\n")
    w("## Verdict")
    w(f"**{DIAGNOSIS_TEXT[audit.diagnosis]}**\n")
    if audit.violated_under:
        w(f"- Violated (under): {', '.join(audit.violated_under)}")
    if audit.violated_over:
        w(f"- Violated (over): {', '.join(audit.violated_over)}")
    w("")
    w("## Original requirement")
    w(f"> {requirement}\n")

    if label_source == "human_confirmed_llm":
        w("## Label provenance")
        w(f"{HUMAN_CONFIRMED_LLM_LABEL_NOTE}\n")

    w("## Atomic requirements")
    w("| ID | Text | Tagged | Agree | Under | Over | Status |")
    w("|----|------|-------:|------:|------:|-----:|--------|")
    for row in audit.coverage:
        w(f"| {row.req_id} | {row.text} | {row.n_tagged} | {row.n_agree} | "
          f"{row.n_under} | {row.n_over} | {row.status} |")
    w("")

    w("## Counterexamples")
    if not audit.counterexamples:
        if label_source == "human_confirmed_llm":
            w("_None — candidate agreed with every confirmed intended label._\n")
        else:
            w("_None — candidate agreed with gold on every probe._\n")
    else:
        for req_id in sorted(audit.counterexamples):
            label = "untagged" if req_id == UNTAGGED else req_id
            w(f"### {label}")
            for r in audit.counterexamples[req_id]:
                p = r.probe
                name_part = f", name={p.name}" if p.name else ""
                w(f"- Input: `{_fmt_inputs(p.inputs)}` ({p.kind}{name_part})")
                cand_verdict = ("ERROR" if r.candidate_label is None
                                else ("ACCEPT" if r.candidate_label else "REJECT"))
                gold_verdict = ("ERROR" if r.gold_label is None
                                else ("ACCEPT" if r.gold_label else "REJECT"))
                w(f"  - Candidate verdict: {cand_verdict}")
                w(f"  - Intended verdict: {gold_verdict} ({r.outcome}-constraint)")
            w("")

    w("## Unauditable requirements — needs human judgment")
    if not audit.unauditable:
        w("_None — every atomic requirement is testable._\n")
    else:
        for r in audit.unauditable:
            w(f"- **{r.id}**: {r.text}")
        w("")

    w("## Probe summary")
    w(f"- Total probes: {audit.n_probes}")
    w(f"- Authored: {audit.n_authored}, Fuzz: {audit.n_fuzz}")
    w(f"- Agreement rate: {audit.agreement_rate:.1%}")
    w(f"- Runtime errors: {audit.runtime_errors}\n")

    w("## Suggested repair")
    w(audit.repair_text or "_Repair suggestion skipped (offline mode)._\n")

    w("## Provenance")
    w(f"- Engine version: {'dev' if reproducible else (engine_version or 'dev')}")
    if not reproducible:
        w(f"- Generated at: {datetime.utcnow().isoformat(timespec='seconds')}Z")
    w("- Seed: 0")
    w(f"- LLM used for repair: {'none' if not audit.repair_text else 'claude-sonnet-4-6'}")
    if label_source == "human_confirmed_llm":
        w("- LLM used for labels: proposed labels were confirmed by a human.")
    else:
        w("- LLM used for labels: **none — labels come from the gold predicate.**")

    return "\n".join(out) + "\n"
