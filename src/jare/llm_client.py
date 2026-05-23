import inspect
import json
import os
from .models import Task, CandidateSpec, SpecAudit

MODEL = "claude-sonnet-4-6"

def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))

def _client():
    if not available():
        raise RuntimeError("ANTHROPIC_API_KEY not set; LLM features unavailable.")
    import anthropic
    return anthropic.Anthropic()

_BASELINE_SYSTEM = (
    "You audit Python predicates against natural-language requirements. "
    "Given a requirement and a candidate predicate's source code, decide whether "
    "the predicate is GOOD (captures the requirement exactly), UNDER-constrained "
    "(accepts inputs the requirement forbids), OVER-constrained (rejects inputs "
    "the requirement allows), or MIXED (both). "
    "Reply with strict JSON: {\"verdict\":\"good|under|over|mixed\",\"reasoning\":\"...\"}."
)

def baseline_judge(task: Task, candidate: CandidateSpec) -> dict:
    client = _client()
    src = inspect.getsource(candidate.predicate)
    user = (
        f"Requirement:\n{task.requirement}\n\n"
        f"Candidate predicate source:\n```python\n{src}\n```\n\n"
        "Return JSON only."
    )
    msg = client.messages.create(
        model=MODEL,
        max_tokens=512,
        system=_BASELINE_SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    text = msg.content[0].text.strip()
    if text.startswith("```"):
        text = text.strip("`").lstrip("json").strip()
    return json.loads(text)

def suggest_repair(task: Task, audit_obj: SpecAudit) -> str:
    client = _client()
    sys_msg = (
        "You suggest concrete repairs to Python predicate specs that have failed "
        "an audit. Output a short, actionable repair as plain prose (3-6 sentences)."
    )
    cand = next(c for c in task.candidates if c.name == audit_obj.candidate_name)
    src = inspect.getsource(cand.predicate)
    cex_lines = []
    for rid, prs in audit_obj.counterexamples.items():
        for r in prs[:1]:
            cex_lines.append(
                f"- {rid}: input={r.probe.inputs} "
                f"candidate={r.candidate_label} gold={r.gold_label}"
            )
    user = (
        f"Requirement:\n{task.requirement}\n\n"
        f"Candidate:\n```python\n{src}\n```\n\n"
        f"Verdict: {audit_obj.diagnosis}\n"
        f"Counterexamples:\n" + "\n".join(cex_lines)
    )
    msg = client.messages.create(
        model=MODEL,
        max_tokens=512,
        system=sys_msg,
        messages=[{"role": "user", "content": user}],
    )
    return msg.content[0].text.strip()
