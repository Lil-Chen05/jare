# JARE — Judge-Assisted Requirement Evaluation

JARE is a deterministic spec-audit workbench. Given a natural-language requirement and a candidate Python predicate spec, it runs differential testing of the candidate against a trusted gold predicate over authored + mutation-generated probes, and emits a Markdown audit report classifying the spec as **GOOD / UNDERCONSTRAINED / OVERCONSTRAINED / MIXED** with concrete counterexamples per atomic requirement.

It is built for the Track-2 Specification Validation hackathon.

## Why this isn't circular

JARE's thesis is "AI can silently miss human intent in generated specs." A naive implementation that uses an LLM to decompose, generate probes, AND judge the spec is exactly the failure mode it warns about. JARE avoids this:

- The LLM only **proposes** (optional auto-decomposition, optional repair text). The pass/fail labels for every probe come from a trusted gold predicate (in evaluation) or a human confirming concrete examples (in deployment).
- The engine runs fully offline. No `ANTHROPIC_API_KEY`, no network calls. The live demo never depends on the cloud.
- Every audit report's "Provenance" section ends with the line **"LLM used for labels: none — labels come from the gold predicate."** — the absence of LLM judgment is visible to the reader.

## Run the demo

```bash
pip install -e .
jare audit tasks.passwords under --out /tmp/r.md
# Verdict: UNDERCONSTRAINED. Violated (under): R2, R3, R5, R6.
```

A committed worked example: [`examples/passwords_under/audit_report.md`](examples/passwords_under/audit_report.md).

## Run the benchmark

8 security-adjacent tasks (passwords, usernames, emails, URLs, path sanitizers, role access, token expiry, rate limits), each with a planted GOOD, UNDER, and OVER candidate.

```bash
python -c "from pathlib import Path; from jare.benchmark_runner import run_all; run_all(Path('benchmark/results.csv'), False)"
```

Current results (offline, no LLM baseline):

| Category | n | JARE correct | JARE localized | Baseline |
|---|--:|--:|--:|---|
| GOOD       | 8 | 8/8 | 8/8 | skipped |
| UNDER      | 8 | 8/8 | 7/8 | skipped |
| OVER       | 8 | 8/8 | 7/8 | skipped |

The two localization misses are honest: one task's planted defect is a multi-clause input that JARE attributes to the wrong subset of atomic requirements; the other surfaces an over-disagreement on an untagged probe. Both are correctly classified GOOD/UNDER/OVER — only the per-requirement attribution differs.

To run the mandatory LLM baseline (asks `claude-sonnet-4-6` "is this spec correct?" with the requirement + the candidate's source code), set the key and add `True`:

```bash
ANTHROPIC_API_KEY=… python -c "from pathlib import Path; from jare.benchmark_runner import run_all; run_all(Path('benchmark/results.csv'), True)"
```

## Architecture (one paragraph)

`src/jare/` contains the engine: `models` (dataclasses), `spec_runner` (predicate-with-exception-trap), `differential` (per-probe scoring), `probes` (authored + mutation-generated assembly), `auditor` (classification), `report_writer` (Markdown), `llm_client` (env-gated optional). `tasks/<name>.py` modules expose `TASK: Task` containing the requirement, atomic clauses, gold predicate, three candidates, authored single-fault probes, seed input, and mutators. `benchmark/run_benchmark.py` iterates all tasks × all candidates.

## Limitations

- **Small benchmark.** 24 candidates over 8 tasks. Planted defects are designed to be detectable, not adversarial.
- **No correctness guarantee.** JARE finds *evidence* of spec/intent misalignment via executed probes. It does not prove the spec is correct.
- **CLI is an evaluation harness.** The v1 CLI audits benchmark tasks that ship a gold predicate. The no-gold "audit your own spec by having the LLM propose labels for a human to confirm" deployment mode is described in `PLANNING_MEMO.md` but is not implemented in this prototype.
- **Probe coverage is finite.** Authored single-fault probes are exhaustive per requirement, but mutation-based fuzz may not reach pathological inputs. The reachability test asserts every *planted* defect is reachable; user-supplied specs may have defects the probe set doesn't surface.

## Reading further

- `PLANNING_MEMO.md` — locked architectural decisions and the project's research framing
- `CLAUDE.md` — instructions for AI coding assistants working in this repo
- `examples/` — three committed audit reports demonstrating UNDER, UNDER, and OVER outcomes
