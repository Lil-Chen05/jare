# JARE — Judge-Assisted Requirement Evaluation

JARE is a deterministic spec-audit workbench. Given a natural-language requirement and a candidate Python predicate spec, it runs differential testing of the candidate against a trusted gold predicate over authored + mutation-generated probes, and emits a Markdown audit report classifying the spec as **GOOD / UNDERCONSTRAINED / OVERCONSTRAINED / MIXED** with concrete counterexamples per atomic requirement.

It is built for the Track-2 Specification Validation hackathon.

## Why this isn't circular

JARE's thesis is "AI can silently miss human intent in generated specs." A naive implementation that uses an LLM to decompose, generate probes, AND judge the spec is exactly the failure mode it warns about. JARE avoids this:

- The LLM only **proposes** (optional auto-decomposition, optional repair text, optional no-gold probe labels). The pass/fail labels for every probe come from a trusted gold predicate (in evaluation) or a human confirming concrete examples (in deployment).
- The core engine and benchmark run fully offline. No `ANTHROPIC_API_KEY`, no network calls for the gold-oracle audit path.
- Every audit report states where labels came from: either the trusted gold predicate, or LLM-proposed labels that were explicitly confirmed by a human.

## Run the demo

```bash
pip install -e .
jare audit tasks.passwords under --out /tmp/r.md
# Verdict: UNDERCONSTRAINED. Violated (under): R2, R3, R5, R6.
```

A committed worked example: [`examples/passwords_under/audit_report.md`](examples/passwords_under/audit_report.md).

## Audit your own inline spec

For a no-gold demo, `audit-spec` asks the LLM for a small set of proposed probes and intended labels, then shows each label for human confirmation before classifying the predicate:

```bash
ANTHROPIC_API_KEY=… jare audit-spec \
  --requirement "Passwords must be at least 8 characters and contain a digit." \
  --spec 'lambda p: len(p) >= 8'
```

The report explicitly says: "Labels in this report were proposed by an LLM and confirmed by a human (you), not by a trusted oracle. The classification depends on the labels you confirmed."

## Run the benchmark

9 security-adjacent tasks (passwords, usernames, emails, URLs, path sanitizers, role access, token expiry, rate limits, session timeout). Each task ships a GOOD candidate plus planted UNDER/OVER candidates; 8 tasks also ship one adversarial candidate engineered to be plausible-looking to a code-reading LLM judge (off-by-one boundaries, sneaky over-rejections, encoding gaps). 35 candidates in total.

```bash
jare benchmark
```

Current results (offline, no LLM baseline):

| Category | n | JARE correct | JARE localized | Baseline |
|---|--:|--:|--:|---|
| GOOD       |  9 |  9/9  | 9/9  | skipped |
| UNDER      | 10 | 10/10 | 9/10 | skipped |
| OVER       | 16 | 16/16 | 15/16 | skipped |

Adversarial-only (10 candidates): JARE correct 10/10 (baseline skipped).

The two localization misses are pre-existing and honest: one task's planted defect is a multi-clause input that JARE attributes to the wrong subset of atomic requirements; the other surfaces an over-disagreement on an untagged probe. Both are correctly classified GOOD/UNDER/OVER — only the per-requirement attribution differs.

To run the mandatory LLM baseline (asks `claude-sonnet-4-6` "is this spec correct?" with the requirement + the candidate's source code), set the key and pass `--baseline`:

```bash
ANTHROPIC_API_KEY=… jare benchmark --baseline
```

## Architecture (one paragraph)

`src/jare/` contains the engine: `models` (dataclasses), `spec_runner` (predicate-with-exception-trap), `differential` (per-probe scoring), `probes` (authored + mutation-generated assembly), `auditor` (classification), `report_writer` (Markdown), `llm_client` (env-gated optional). `tasks/<name>.py` modules expose `TASK: Task` containing the requirement, atomic clauses, gold predicate, three candidates, authored single-fault probes, seed input, and mutators. `benchmark/run_benchmark.py` iterates all tasks × all candidates.

## Limitations

- **Small benchmark.** 35 candidates over 9 tasks. Planted defects are designed to be detectable; the 10 adversarial candidates are designed to be plausible-looking but still execution-distinguishable.
- **Adversarial candidates are knowledge-of-baseline.** The 10 adversarial candidates (8 boundary/sneaky-over candidates on existing tasks plus 2 on `session_timeout`) were authored after observing the baseline LLM judge's typical failure modes. The "baseline-fooled" count is suggestive of where execution-grounded auditing helps, not a fair head-to-head benchmark. Two themes originally considered — Unicode trap and regex anchoring — were dropped because they don't surface against Python's Unicode-aware `str` methods and `urlparse`-based gold predicates respectively.
- **No correctness guarantee.** JARE finds *evidence* of spec/intent misalignment via executed probes. It does not prove the spec is correct.
- **No-gold mode depends on confirmed labels.** `audit-spec` is demo/deployment-oriented, not benchmark ground truth. Its classification is only as reliable as the LLM-proposed labels the human confirmed.
- **Probe coverage is finite.** Authored single-fault probes are exhaustive per requirement, but mutation-based fuzz may not reach pathological inputs. The reachability test asserts every *planted* defect is reachable; user-supplied specs may have defects the probe set doesn't surface.

## Reading further

- `PLANNING_MEMO.md` — locked architectural decisions and the project's research framing
- `CLAUDE.md` — instructions for AI coding assistants working in this repo
- `examples/` — three committed audit reports demonstrating UNDER, UNDER, and OVER outcomes
# jare
