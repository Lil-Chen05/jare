import inspect
import json
import os
from .models import LabeledProbe, Task, CandidateSpec, SpecAudit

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
    text = msg.content[0].text
    try:
        parsed = _json_from_message(text)
    except (json.JSONDecodeError, ValueError) as exc:
        # Don't crash the whole benchmark on one malformed response; record it as an
        # error verdict so the row still lands in results.csv.
        return {"verdict": "error", "reasoning": f"json_parse_failed: {exc}; raw={text[:200]!r}"}
    if not isinstance(parsed, dict) or "verdict" not in parsed:
        return {"verdict": "error", "reasoning": f"unexpected_shape: {str(parsed)[:200]!r}"}
    return parsed

def _json_from_message(text: str) -> object:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.startswith("json"):
            text = text[4:].strip()
    return json.loads(text)

def propose_labeled_probes(requirement: str, spec_source: str, *,
                           n: int = 6) -> list[LabeledProbe]:
    client = _client()
    sys_msg = (
        "You propose concrete behavioral probes for auditing a Python predicate "
        "against a natural-language requirement. You only propose labels; a human "
        "will confirm them before they are trusted. Return strict JSON only."
    )
    user = (
        f"Requirement:\n{requirement}\n\n"
        f"Candidate predicate:\n```python\n{spec_source}\n```\n\n"
        f"Propose {n} diverse probes. Return JSON with this shape:\n"
        "{\"probes\":[{\"name\":\"short_snake_case\","
        "\"inputs\":[\"positional arg 1\"],"
        "\"intended_label\":true,"
        "\"rationale\":\"one short sentence\"}]}\n"
        "Use inputs as a JSON array of positional arguments for the predicate. "
        "Set intended_label to true when the requirement says the input should be "
        "accepted, and false when it should be rejected."
    )
    msg = client.messages.create(
        model=MODEL,
        max_tokens=1200,
        system=sys_msg,
        messages=[{"role": "user", "content": user}],
    )
    data = _json_from_message(msg.content[0].text)
    rows = data["probes"] if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ValueError("LLM probe response must be a JSON list or {'probes': [...]} object.")

    probes: list[LabeledProbe] = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each LLM probe must be a JSON object.")
        inputs = row.get("inputs")
        if not isinstance(inputs, list):
            raise ValueError("Each LLM probe must include inputs as a JSON array.")
        label = row.get("intended_label")
        if not isinstance(label, bool):
            raise ValueError("Each LLM probe must include a boolean intended_label.")
        probes.append(LabeledProbe(
            inputs=tuple(inputs),
            intended_label=label,
            name=row.get("name"),
            rationale=row.get("rationale"),
        ))
    return probes[:n]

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
