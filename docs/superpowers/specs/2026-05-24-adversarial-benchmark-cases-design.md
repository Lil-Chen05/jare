# Adversarial benchmark cases — design

**Date:** 2026-05-24
**Status:** Approved (pending user review of this written spec)

## Motivation

Current benchmark: 24 candidates over 8 tasks (`good`/`under`/`over` for each). On a recent run with `--baseline`, JARE classified 24/24 correctly and localized 22/24; the LLM-as-judge baseline classified 21/24. The baseline's three failures were all "hallucinated missing constraints" on correct specs — its failure mode in this suite is over-cautious, not subtle-logic-blind.

That means the current results understate the practical value of execution-grounded auditing. The benchmark needs cases that target LLM blindspots the suite currently doesn't exercise: boundary off-by-one, Unicode/encoding traps, sneaky-but-plausible extra constraints, and regex subtlety. These are exactly the failures an execution oracle catches and a code-reading LLM does not.

## Scope

- **One new adversarial candidate added to each of the 8 existing tasks.** Themed to fit that task's domain naturally.
- **One new task `session_timeout`** with three candidates (`good`, `strict_lt_under`, `case_insensitive_lockout_over`), boundary-heavy by construction.
- **Net: 11 new candidates.** Benchmark grows 24 → 35.

Out of scope: engine changes, mutator-framework changes, `Task` dataclass changes, `mixed`-typed candidates, additional new tasks, changes to `auditor`/`differential`/`probes`/`report_writer`.

## Adversarial candidates on existing tasks

One new candidate per task. Each is engineered so that source-reading by an LLM judge looks plausible, but a concrete probe makes the bug visible.

| Task | Candidate name | Theme | Expected diagnosis | Expected violated | Defect summary |
|---|---|---|---|---|---|
| `passwords` | `unicode_under` | Unicode | UNDER | `R2`, `R3`, `R5` | `.isupper()`/`.islower()`/non-alnum checks succeed for Cyrillic/Arabic-Indic characters, satisfying clauses without the ASCII content the requirement implies. |
| `usernames` | `boundary_over` | Off-by-one | OVER | `__untagged__` | Length check uses `>` where requirement says "at least N" — rejects exactly-N-character usernames. |
| `email_allowlist` | `no_plus_aliases_over` | Sneaky over | OVER | `__untagged__` | Adds `"+" not in local_part`. Frames as "good email hygiene"; not in requirement; rejects `alice+work@allowed.com`. |
| `url_allowlist` | `unanchored_regex_under` | Regex anchoring | UNDER | `R1` (host-allowlist clause) | Uses `re.search` instead of anchored match, accepting `attacker.com?host=example.com`. |
| `path_sanitizer` | `encoded_traversal_under` | Encoding | UNDER | `R1` (traversal-rejection clause) | Blocks literal `../` but not `%2e%2e/` or `..\`. |
| `role_access` | `strict_lt_over` | Boundary | OVER | `__untagged__` | Role hierarchy uses `<` instead of `<=`; user with exactly the required role is rejected. |
| `token_expiry` | `off_by_one_under` | Boundary | UNDER | `R1` (24h-window clause) | Accepts `elapsed <= 24*3600 + 1` (slop), so a one-second-expired token is admitted. |
| `rate_limit` | `strict_gt_under` | Boundary | UNDER | `R2` (max-rate clause) | Rejects only on `count > 100`, so request #101 is allowed when the requirement caps at 100/min. |

Each candidate is appended to its task's `CANDIDATES` list. Each task gets **1–2 new authored probes** targeting the specific input the adversarial candidate is engineered to mishandle (the exact-boundary value, the Unicode `А`, the `%2e%2e/`, etc.). Mutators are unchanged — they already cover the surrounding clauses.

## New task: `session_timeout`

Boundary-heavy task designed from the start to fool a code-reading LLM judge.

**Requirement (NL):**
> A session is valid if the user's last activity was within the past 30 minutes AND the user is not on the lockout list.

**Atomic requirements:**
- `R1`: `(now - last_activity) <= 30 minutes`
- `R2`: `user not in lockout_list`

**Inputs:** `spec(now: int, last_activity: int, user: str, lockout_list: frozenset[str]) -> bool`. Epoch seconds; `frozenset` so probes/mutators carry a hashable container.

**Gold predicate:**
```python
def gold(now, last_activity, user, lockout_list):
    return (now - last_activity) <= 30 * 60 and user not in lockout_list
```

**Candidates:**

| Name | Sketch | Expected | Why baseline likely fails |
|---|---|---|---|
| `good` | Independent rewrite — `30*60` literal, `not in` exact match. | GOOD | Plain. |
| `strict_lt_under` | `(now - last_activity) < 30*60 and user not in lockout_list` | UNDER (R1) | "Within the past 30 minutes" reads as `<` in English; LLM nods. JARE's `at_boundary_30min` probe (delta exactly `30*60`, gold=True) catches it. |
| `case_insensitive_lockout_over` | `user.lower()` compared against `bad.lower()` for `bad in lockout_list`, plus the gold R1 check. | OVER (`__untagged__`) | Looks like "more robust comparison." Probe `user="Alice"`, `lockout={"alice"}` — gold accepts (exact `"Alice"` not in set), candidate rejects. |

**Authored probes:**
- `canonical_good` — delta 5 min, empty lockout. Gold=True. Untagged.
- `at_boundary_30min` — delta exactly `30*60`, empty lockout. Gold=True. Untagged. *(Surfaces `strict_lt_under`.)*
- `just_past_boundary` — delta `30*60 + 1`. Gold=False. Tag `R1`.
- `in_lockout` — fresh delta, user in lockout. Gold=False. Tag `R2`.
- `case_differs_from_lockout` — `user="Alice"`, lockout `{"alice"}`, fresh delta. Gold=True. Untagged. *(Surfaces `case_insensitive_lockout_over`.)*

**`seed_valid`:** `(1_700_000_000, 1_700_000_000 - 5*60, "alice", frozenset())`.

**Mutators:**
- `("R1", _mut_break_R1)` — set `last_activity = now - 31*60`, keep R2 satisfied.
- `("R2", _mut_break_R2)` — add `user` to a fresh lockout `frozenset({user})`, keep R1 satisfied.
- `(None, _mut_within_valid)` — jitter `now` and `last_activity` together while keeping delta ≤ `30*60` and user out of lockout.

## Acceptance criteria

For each new candidate (11 total):

1. JARE's diagnosis matches `expected_diagnosis`.
2. JARE's `violated_under` / `violated_over` matches `expected_violated`.
3. The probe set actually exposes the defect — verified by the existing `test_planted_defects_reachable.py` invariant.
4. The existing `test_single_fault_invariant.py` continues to pass for `session_timeout`'s mutators.

**Measured (not asserted) stretch goal:** at least 6 of the 9 non-`good` adversarial candidates cause the LLM baseline to misclassify. Reported in the benchmark summary; not gated in CI (baseline is non-deterministic).

## Tests

- **New file:** `tests/test_session_timeout_task.py` — same shape as `tests/test_passwords_task.py`. Asserts each of `session_timeout`'s 3 candidates classifies to its `expected_diagnosis` and localizes correctly.
- **Existing per-task test files** (`tests/test_<task>_task.py`) get one new assertion each for the new adversarial candidate added to that task.
- **`test_single_fault_invariant.py`** and **`test_planted_defects_reachable.py`** pick up `session_timeout` automatically once it's added to whatever module list they iterate. Verify they do (and add the module if they use a hardcoded list rather than discovery).

## Benchmark runner changes

- Append `"tasks.session_timeout"` to `TASK_MODULES` in `src/jare/benchmark_runner.py`.
- After the existing per-category summary table, print an **adversarial-only sub-summary**. The adversarial set is the 10 non-`good` candidates introduced by this spec: 8 added to existing tasks (all non-`good`) plus `strict_lt_under` and `case_insensitive_lockout_over` on `session_timeout`. Report: how many JARE got right, how many the baseline got wrong, and how many JARE got right while the baseline got wrong (the headline "baseline-fooled" number).
- `results.csv` schema unchanged.

## README delta

- Re-run the benchmark with `--baseline` and update the results table.
- Add the adversarial-only sub-summary line to the README.
- Add one sentence under **Limitations**:
  > The adversarial candidates were authored with knowledge of the baseline LLM judge's typical failure modes (boundary errors, Unicode handling, plausible-sounding extras, regex anchoring). The baseline-fooled count is suggestive of where execution-grounded auditing helps, not a fair head-to-head benchmark.

## Open questions / risks

- **Baseline cost.** Adding 11 candidates means 11 extra LLM calls per `--baseline` run. Acceptable for hackathon scale; flag if it becomes painful.
- **Localization for `unicode_under` on `passwords`.** The candidate violates R2/R3/R5 simultaneously (all three character-class clauses fall to the same Cyrillic input). The probe must be tagged carefully — likely needs three separate single-fault probes (Cyrillic-only-for-upper, Cyrillic-only-for-lower, Cyrillic-only-for-special) rather than one mega-probe, otherwise localization will collapse to `__untagged__`.
- **`role_access/strict_lt_over`.** Depends on how the existing task models its role hierarchy. Implementation may need to revise the candidate based on that task's actual clause structure.
- **Expected-violated requirement IDs.** The `expected_violated` column in the existing-tasks table names requirement IDs (`R1`, `R2`, etc.) that match the *intuitive* clause numbering, but the actual `R_i` numbering used by `url_allowlist`, `path_sanitizer`, `role_access`, `token_expiry`, and `rate_limit` was not re-verified while writing this spec. During implementation, open each task module and align `expected_violated` to the real atomic-requirement IDs before authoring the candidate. If the alignment changes the defect's reachable probe shape, revisit that row.
