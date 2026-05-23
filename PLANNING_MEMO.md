# JARE Planning Memo (Sharpened Concept + Locked Decisions)

This is the authoritative planning doc for the build. It supersedes the rough framing
in `JARE_claude_project_context/` where they conflict. Teammates writing the report and
demo should read this first.

---

## Top-line verdict

The concept is sound and weekend-sized, but it has two issues we are deliberately fixing:

1. **The circularity problem (critical).** Our thesis is "AI can silently miss human
   intent." But if JARE uses an LLM to decompose the requirement, an LLM to generate
   probes, and an LLM to judge the spec, then JARE is an AI checking an AI against a
   human requirement — the exact failure mode we warn about. **Fix:** the LLM only
   *proposes* (decomposition text, probe ideas, repair prose). The pass/fail *labels*
   come from a trusted reference oracle (in evaluation) or from a human confirming a
   short, concrete list of examples (in deployment). Execution + oracle dispose. The LLM
   is never the silent final judge.

2. **The "VeriSpecGen-lite" risk (positioning).** VeriSpecGen already decomposes NL into
   atomic requirements, generates requirement-targeted tests, attributes failures, and
   repairs clauses. That is most of our pipeline, for Lean. **Fix:** our defensible delta
   is narrow and we state it plainly — executable Python predicates (runs anywhere, no
   proof assistant), an explicit under/over/mixed/ambiguous diagnosis taxonomy, an explicit
   "ambiguous / needs human decision" bucket, a developer-facing audit report as the
   primary artifact, and a measured comparison against the obvious baseline (just asking
   an LLM "is this spec correct?"). That baseline comparison is mandatory, not optional.

---

## Locked architecture decisions (2026-05-23)

- **LLM usage:** deterministic core + optional LLM. The audit engine runs fully offline
  with no API key. Atomic requirements and probe sets live in the task files. LLM calls
  (auto-decomposition, prose repair) activate only if `ANTHROPIC_API_KEY` is present. The
  live demo never depends on the network.
- **Spec representation:** one format only — an executable Python predicate
  `spec(*inputs) -> bool`. No JSON/YAML/Lean spec formats in the MVP.
- **Detection mechanism:** differential testing of the candidate predicate against a gold
  (oracle) predicate over a set of behavioral probes. Disagreements are counterexamples.
- **Build scope today:** full build — engine + CLI, 8-task benchmark (good/under/over
  each), 3 worked example reports, eval script with LLM-baseline comparison, README.

---

## 1. Clearest one-sentence version

> JARE turns the vague question "does this AI-generated spec match what I actually asked
> for?" into a concrete, human-checkable list of labeled input/output examples and
> per-requirement coverage — by generating behavioral probes and surfacing exactly the
> inputs where the spec and the stated intent disagree.

The operative word is **concrete**: JARE converts an abstract spec-vs-intent comparison
into failing examples a human can confirm in seconds.

## 2. Exact input and output

**Input**
- A natural-language requirement (string).
- A candidate spec as an executable Python predicate `spec(*inputs) -> bool`.
- Optional: a reference implementation (enables a second differential mode).

**Output:** a Markdown Spec Audit Report. Where each field's ground truth comes from:

| Report field | Source | Trust |
|---|---|---|
| Atomic requirements (R1..Rn) | authored (or LLM, human-reviewable) | shown for review |
| Probes (inputs per requirement) | authored edge cases + random fuzz | needn't be trusted, just diverse |
| Intended label per probe | gold oracle (eval) / LLM-then-human (deploy) | **the crux** |
| Spec verdict per probe | run the candidate predicate | fully trusted (execution) |
| Counterexample | input where spec verdict != intended label | as trusted as the label |
| Under/over diagnosis | direction of disagreement | derived |
| Suggested repair | LLM or template | advisory only |

Principle: **the LLM proposes, execution and the oracle/human dispose.**

## 3. Smallest realistic MVP (what we built today)

A task = `{requirement, atomic_requirements, gold_predicate, candidate_predicates}`.
Probes = authored named edge cases (tagged to the requirement they stress) + random fuzz.
Differential test candidate vs gold; classify; emit Markdown. The engine needs no LLM —
the gold predicate is the oracle and the LLM only makes output legible.

## 4. Demo story (90 seconds)

1. Show the trap: a plain password requirement and an AI spec that *looks* fine
   (`len(p) >= 12 and any(c.isdigit() for c in p)`).
2. Show code passing it: AI implementation passes AI tests that match the AI spec. CI is green.
3. Run JARE: `UNDERCONSTRAINED. Misses R2/R3/R5/R6. Counterexample: username="nino",
   password="ninonino12345" — spec accepts, requirement forbids.`
4. Punchline: the code was correct *with respect to the spec*; the spec was the bug, and
   nothing downstream could catch it because everything trusts the spec.
5. Credibility beat: contrast with a plain "is this spec correct?" LLM query that is
   vaguer and gives no concrete counterexample.

## 5. Difference from CI/CD, normal tests, PBT

Be honest: mechanically JARE *is* differential/property-based testing. The difference is:
- the **object under test is the spec**, not the code;
- the **oracle is the natural-language intent** (decomposed) plus a trusted reference or
  human confirmation — not a self-generated property (that is the circularity answer);
- the **output is a requirement-level coverage audit for human review**, not pass/fail.

Do **not** claim PBT-for-specs is novel.

## 6. Related work to acknowledge

- **VeriSpecGen** — nearest neighbor; same loop for Lean. Distinguish: executable Python,
  audit report as primary artifact, under/over/mixed/ambiguous taxonomy, baseline comparison.
- **Property-based testing for LLM-synthesized Lean specs** (proofsandintuitions, 2026) — prior art for PBT-on-specs.
- **lean-tcb (OathTech)** — surfaces which declarations to trust; different question.
- **formal-specification-ide (Atlas Computing)** — spec authoring/review, not auditing.
- **Vericoding benchmark** — JARE validates the spec before it becomes the trusted oracle.
- Methodological lineage: **differential testing** and **mutation testing** (our benchmark
  uses planted mutations).

## 7. What to explicitly avoid building

Lean/Dafny/Verus, a CEGIS auto-repair loop, a UI before the engine + report are done,
requirement *elicitation* (that's Track 1), multi-model/cross-model disagreement, multiple
spec formats, letting the LLM be the silent final judge, and any "proves correctness" /
"guarantees intent" claim.

## 8. Final research claim

> On a controlled benchmark of security-adjacent programming tasks where we plant known
> under- and over-constraints into otherwise-plausible specs, a structured
> probe-and-differential-test workbench detects **X%** of planted defects and localizes
> them to the violated atomic requirement, with a **Y%** false-flag rate on correct specs
> — outperforming the natural baseline of directly asking an LLM "is this spec correct?"

Modest, measurable, claims detection + localization (not correctness).

## 9. Benchmark (quick but credible)

Planted defects with known ground truth (we author everything, so the correct diagnosis is
known). 8 tasks, each with good/underconstrained/overconstrained specs (~24 specs).
Metrics: detection rate (under), detection rate (over), localization accuracy (right
requirement?), false-flag rate on good specs, counterexample validity. Mandatory baseline:
the same specs through a single "is this spec correct?" LLM prompt. The gold spec is used
ONLY to score JARE, never given to JARE as input.

## 10. Repo + PDF contents

**Repo:** `src/jare/` engine + CLI; `tasks/` benchmark; `examples/` committed audit
reports; `benchmark/run_benchmark.py` + `results.csv`; `tests/`; `README.md`; this memo.

**PDF:** the hackathon's required sections, plus (a) the VeriSpecGen distinction paragraph
in Related Work to pre-empt "this already exists," and (b) an unflinching circularity
paragraph in Limitations: JARE relies on generated probes and (without a gold oracle)
LLM-interpreted labels, so it inherits the fallibility it targets; its mitigation is making
mismatches concrete and cheap for a human to confirm, not removing human judgment. Keep the
dual-use appendix.

**Name note:** "Judge" in JARE invites the LLM-as-judge circularity question. Be ready to
explain the judge is *assisted by executed probes and a reference oracle*, not an LLM
verdict in isolation.
