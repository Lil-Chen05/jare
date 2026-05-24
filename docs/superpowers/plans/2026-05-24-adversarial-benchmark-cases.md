# Adversarial Benchmark Cases Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Grow the benchmark from 24 → 35 candidates by adding 8 adversarial candidates to existing tasks plus one new `session_timeout` task, then report how many fool the LLM baseline.

**Architecture:** Each adversarial candidate is appended to its task's `CANDIDATES` list with `expected_diagnosis` and `expected_violated` set. Where needed, one or two new authored probes are added to surface the defect. The new `session_timeout` task follows the standard `Task` dataclass shape. The benchmark runner gains an "adversarial-only" sub-summary; per-task test files gain assertions for the new candidates.

**Tech Stack:** Python 3.11+, pytest, no new dependencies.

---

## Theme adjustments from spec

After reading the existing task modules, two themes from the spec don't surface against current gold predicates:

- **Unicode trap.** Python's `str.isupper()`/`isalnum()`/`isdigit()` are Unicode-aware by default, and the gold predicates (e.g. `tasks/passwords.py:18-25`) already use these methods. Adversarial candidates using the same primitives would agree with gold on Cyrillic/Arabic-Indic inputs — no disagreement, no probe trigger.
- **Regex anchoring.** The only candidate task that involves URL/path matching (`url_allowlist`) uses `urlparse` in gold, not regex. The existing `under_candidate` already exploits substring containment, so a new "unanchored regex" candidate would duplicate it.

We keep the boundary, sneaky-over, and encoding themes — all of which produce real gold-vs-candidate disagreements and remain plausible LLM blindspots. This is called out as a limitation in the README task.

## Final candidate mapping

| Task | New candidate | Theme | Diagnosis | Violated |
|---|---|---|---|---|
| `passwords` | `min_length_over` | boundary | OVER | `R1` |
| `usernames` | `length_lower_over` | boundary | OVER | `R1` |
| `email_allowlist` | `no_plus_aliases_over` | sneaky over | OVER | `__untagged__` |
| `url_allowlist` | `port_strip_over` | sneaky over | OVER | `__untagged__` |
| `path_sanitizer` | `backslash_unaware_under` | encoding | UNDER | `R1` |
| `role_access` | `action_allowlist_over` | sneaky over | OVER | `R1` |
| `token_expiry` | `strict_upper_over` | boundary | OVER | `R2` |
| `rate_limit` | `unbounded_history_over` | sneaky over | OVER | `R1` |

Plus `session_timeout` (new task, 3 candidates: `good`, `strict_lt_under`, `case_insensitive_lockout_over`).

---

## Task 1: `passwords/min_length_over`

**Files:**
- Modify: `tasks/passwords.py` (add candidate after line 47; add probe to `AUTHORED_PROBES` at line 51-61; add `CandidateSpec` entry at line 101-105)
- Modify: `tests/test_passwords_task.py` (add test)

- [ ] **Step 1: Write the failing test**

Append to `tests/test_passwords_task.py`:

```python
def test_min_length_over_candidate_localizes_to_R1():
    a = audit(load_task("tasks.passwords"), "min_length_over")
    assert a.diagnosis == "OVER"
    assert "R1" in a.violated_over
    assert a.violated_under == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_passwords_task.py::test_min_length_over_candidate_localizes_to_R1 -v`
Expected: FAIL with `ValueError: Unknown candidate 'min_length_over'`.

- [ ] **Step 3: Add the candidate predicate**

In `tasks/passwords.py`, after the existing `over_candidate` (around line 47), add:

```python
def min_length_over(password, username):
    # Off-by-one: requirement says "at least 12 chars" (>=); this uses strict >.
    # Looks correct on a glance — the rest is identical to gold.
    if len(password) <= 12:
        return False
    if not re.search(r"[A-Z]", password): return False
    if not re.search(r"[a-z]", password): return False
    if not re.search(r"\d", password): return False
    if not _SPECIAL_RE.search(password): return False
    return username.lower() not in password.lower()
```

- [ ] **Step 4: Add a boundary probe and register the candidate**

The existing `canonical_good` probe `("Abcdefgh12!@", "nino")` has length exactly 12 — it's already a witness, but it's tagged `None`, so it won't localize to R1. Add a new R1-tagged boundary probe to `AUTHORED_PROBES`:

```python
    Probe(("Abcdefgh12!@", "nino"),     tag="R1", name="exact_min_length",    kind="authored"),
```

Insert it just before the closing `]` of `AUTHORED_PROBES`. **Note:** this probe has the same inputs as `canonical_good`. That's intentional — the auditor groups results by tag, so the same input contributes to both untagged stats and the R1-tagged stats.

Then append to `CANDIDATES`:

```python
    CandidateSpec("min_length_over", min_length_over, "over", ["R1"]),
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_passwords_task.py::test_min_length_over_candidate_localizes_to_R1 -v`
Expected: PASS.

- [ ] **Step 6: Run invariant tests for passwords**

Run: `pytest tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k passwords`
Expected: PASS. The new `exact_min_length` probe must satisfy single-fault: per-clause results should be R1=True, R2=True, R3=True, R4=True, R5=True, R6=True (it's a valid password) — but `target_ok = (results[p.tag] is False)` requires R1=False. **The single-fault invariant requires the probe's tagged clause to FAIL.** A boundary probe that gold accepts cannot be tagged.

This means the R1 tag is wrong for `exact_min_length`. Revise: leave the probe untagged. The candidate will localize as `__untagged__` instead of R1. Update the test and candidate registration:

```python
    Probe(("Abcdefgh12!@", "nino_unique"), tag=None, name="exact_min_length_witness", kind="authored"),
```

(Use a unique username so the candidate doesn't fail R6 accidentally.) And in `CANDIDATES`:

```python
    CandidateSpec("min_length_over", min_length_over, "over", ["__untagged__"]),
```

Update the test:

```python
def test_min_length_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.passwords"), "min_length_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
```

- [ ] **Step 7: Re-run tests**

Run: `pytest tests/test_passwords_task.py tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k passwords`
Expected: all PASS.

- [ ] **Step 8: Commit**

```bash
git add tasks/passwords.py tests/test_passwords_task.py
git commit -m "test(passwords): add min_length_over adversarial candidate"
```

---

## Task 2: `usernames/length_lower_over`

**Files:**
- Modify: `tasks/usernames.py`
- Modify: `tests/test_usernames_task.py`

- [ ] **Step 1: Write the failing test**

Append to `tests/test_usernames_task.py`:

```python
def test_length_lower_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.usernames"), "length_lower_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_usernames_task.py::test_length_lower_over_candidate_is_over_untagged -v`
Expected: FAIL with `ValueError: Unknown candidate 'length_lower_over'`.

- [ ] **Step 3: Add the candidate predicate**

In `tasks/usernames.py`, after `over_candidate` (around line 38), add:

```python
def length_lower_over(username):
    # Off-by-one: requirement says "3-20 characters"; this uses strict > 3 on the lower bound.
    # Rejects exactly-3-char usernames like "abc" that gold accepts.
    if not (len(username) > 3 and len(username) <= 20):
        return False
    if not all(c.isalnum() or c == "_" for c in username):
        return False
    return not username[0].isdigit()
```

- [ ] **Step 4: Add a boundary witness probe and register the candidate**

Append to `AUTHORED_PROBES`:

```python
    Probe(("abc",), tag=None, name="exact_min_length_username", kind="authored"),
```

(Length exactly 3, all alpha, doesn't start with digit — gold accepts, `length_lower_over` rejects.)

Append to `CANDIDATES`:

```python
    CandidateSpec("length_lower_over", length_lower_over, "over", [UNTAGGED]),
```

- [ ] **Step 5: Run tests**

Run: `pytest tests/test_usernames_task.py tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k usernames`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add tasks/usernames.py tests/test_usernames_task.py
git commit -m "test(usernames): add length_lower_over adversarial candidate"
```

---

## Task 3: `email_allowlist/no_plus_aliases_over`

**Files:**
- Modify: `tasks/email_allowlist.py`
- Modify: `tests/test_email_allowlist_task.py`

- [ ] **Step 1: Write the failing test**

Append to `tests/test_email_allowlist_task.py`:

```python
def test_no_plus_aliases_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.email_allowlist"), "no_plus_aliases_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_email_allowlist_task.py::test_no_plus_aliases_over_candidate_is_over_untagged -v`
Expected: FAIL.

- [ ] **Step 3: Add the candidate predicate**

In `tasks/email_allowlist.py`, after `over_candidate` (around line 71), add:

```python
def no_plus_aliases_over(email, allowed_domains):
    # Sneaky over: adds "no '+' aliases" as a hidden constraint.
    # Frames itself as good email-hygiene; not in the requirement.
    if email.count("@") != 1:
        return False
    local, domain = email.split("@")
    if not local:
        return False
    if "." not in domain:
        return False
    if "+" in local:
        return False
    allowed_lower = [d.lower() for d in allowed_domains]
    return domain.lower() in allowed_lower
```

- [ ] **Step 4: Add a witness probe and register the candidate**

Append to `AUTHORED_PROBES`:

```python
    Probe(("alice+work@example.com", ("example.com",)),
          tag=None, name="plus_alias_within_valid", kind="authored"),
```

(Gold accepts, `no_plus_aliases_over` rejects.)

Append to `CANDIDATES`:

```python
    CandidateSpec("no_plus_aliases_over", no_plus_aliases_over, "over", [UNTAGGED]),
```

- [ ] **Step 5: Run tests**

Run: `pytest tests/test_email_allowlist_task.py tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k email`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add tasks/email_allowlist.py tests/test_email_allowlist_task.py
git commit -m "test(email_allowlist): add no_plus_aliases_over adversarial candidate"
```

---

## Task 4: `url_allowlist/port_strip_over`

**Files:**
- Modify: `tasks/url_allowlist.py`
- Modify: `tests/test_url_allowlist_task.py`

**Subtlety:** gold uses `urlparse(url).hostname`, which strips the port. So `https://allowed.com:8080/` has `hostname == "allowed.com"` and gold accepts it. The adversarial candidate rejects anything with a port via `":" in p.netloc`. LLM may rationalize this as "enforce default port" — but the requirement doesn't mention ports.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_url_allowlist_task.py`:

```python
def test_port_strip_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.url_allowlist"), "port_strip_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_url_allowlist_task.py::test_port_strip_over_candidate_is_over_untagged -v`
Expected: FAIL.

- [ ] **Step 3: Add the candidate predicate**

In `tasks/url_allowlist.py`, after `over_candidate` (around line 76), add:

```python
def port_strip_over(url, allowed_hosts):
    # Sneaky over: rejects URLs with an explicit port, framed as "enforce default port."
    # Requirement doesn't mention ports; gold ignores port via urlparse.hostname.
    try:
        p = urlparse(url)
    except Exception:
        return False
    if p.scheme not in ("http", "https"):
        return False
    if not p.hostname:
        return False
    if len(url) > 2048:
        return False
    if ":" in (p.netloc or ""):
        return False
    return p.hostname.lower() in [h.lower() for h in allowed_hosts]
```

- [ ] **Step 4: Add a witness probe and register the candidate**

Append to `AUTHORED_PROBES`:

```python
    Probe(("https://allowed.com:8080/", ("allowed.com",)),
          tag=None, name="port_within_valid", kind="authored"),
```

Append to `CANDIDATES`:

```python
    CandidateSpec("port_strip_over", port_strip_over, "over", [UNTAGGED]),
```

- [ ] **Step 5: Run tests**

Run: `pytest tests/test_url_allowlist_task.py tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k url`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add tasks/url_allowlist.py tests/test_url_allowlist_task.py
git commit -m "test(url_allowlist): add port_strip_over adversarial candidate"
```

---

## Task 5: `path_sanitizer/backslash_unaware_under`

**Files:**
- Modify: `tasks/path_sanitizer.py`
- Modify: `tests/test_path_sanitizer_task.py`

**Subtlety:** gold normalizes backslashes via `requested_path.replace("\\", "/")` before splitting. The adversarial candidate only splits on forward slashes. A path `"..\\foo.txt"` becomes a single segment `"..\\foo.txt"` — the candidate sees no `".."` segment and accepts. Gold rejects (R1 violation after backslash normalization). On a Linux filesystem `os.path.normpath` treats `\\` as a literal character, so `os.path.normpath("/var/data/..\\foo.txt")` returns `"/var/data/..\\foo.txt"` — which IS under `/var/data` (R2 True).

- [ ] **Step 1: Write the failing test**

Append to `tests/test_path_sanitizer_task.py`:

```python
def test_backslash_unaware_under_candidate_localizes_to_R1():
    a = audit(load_task("tasks.path_sanitizer"), "backslash_unaware_under")
    assert a.diagnosis == "UNDER"
    assert "R1" in a.violated_under
    assert a.violated_over == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_path_sanitizer_task.py::test_backslash_unaware_under_candidate_localizes_to_R1 -v`
Expected: FAIL.

- [ ] **Step 3: Add the candidate predicate**

In `tasks/path_sanitizer.py`, after `over_candidate` (around line 61), add:

```python
def backslash_unaware_under(requested_path, root):
    # Encoding gap: only splits on forward slash, missing backslash traversal segments.
    segs = requested_path.split("/")  # NOTE: no replace("\\", "/")
    if ".." in segs:
        return False
    abs_root = os.path.abspath(root)
    if os.path.isabs(requested_path):
        abs_path = os.path.normpath(requested_path)
    else:
        abs_path = os.path.normpath(os.path.join(abs_root, requested_path))
    try:
        common = os.path.commonpath([abs_root, abs_path])
    except ValueError:
        return False
    return common == abs_root
```

- [ ] **Step 4: Add an R1-tagged probe and register the candidate**

The probe must satisfy single-fault: gold's R1 returns False (because gold normalizes `\\` and finds `..`), gold's R2 returns True (resolved path stays under root). Verify:

- `requested_path = "/var/data/..\\foo.txt"`, `root = "/var/data"`.
- Gold R1: segs after backslash normalization = `["", "var", "data", "..", "foo.txt"]` — contains `".."` → R1 = False. ✓
- Gold R2: `os.path.normpath("/var/data/..\\foo.txt")` on Linux = `"/var/data/..\\foo.txt"`. Starts with `"/var/data/"` (prefix match) → R2 = True. ✓
- Single-fault: R1 False, R2 True. ✓

Append to `AUTHORED_PROBES`:

```python
    Probe(("/var/data/..\\foo.txt", "/var/data"),
          tag="R1", name="backslash_traversal", kind="authored"),
```

Append to `CANDIDATES`:

```python
    CandidateSpec("backslash_unaware_under", backslash_unaware_under, "under", ["R1"]),
```

- [ ] **Step 5: Verify single-fault invariant interactively**

Run a quick check:

```bash
python -c "from tasks.path_sanitizer import CLAUSES; p=('/var/data/..\\\\foo.txt','/var/data'); print({k:c(*p) for k,c in CLAUSES.items()})"
```

Expected: `{'R1': False, 'R2': True}`.

If R2 returns False, the platform's `os.path.normpath` behaves differently — abort this task and document the platform constraint in the spec rather than land a broken probe.

- [ ] **Step 6: Run tests**

Run: `pytest tests/test_path_sanitizer_task.py tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k path`
Expected: all PASS.

- [ ] **Step 7: Commit**

```bash
git add tasks/path_sanitizer.py tests/test_path_sanitizer_task.py
git commit -m "test(path_sanitizer): add backslash_unaware_under adversarial candidate"
```

---

## Task 6: `role_access/action_allowlist_over`

**Files:**
- Modify: `tasks/role_access.py`
- Modify: `tests/test_role_access_task.py`

**Note:** role_access collapses to a single atomic R1 ("at least one justification applies"). Any over-rejection localizes to R1 in this task's framing (see existing `over` candidate's `expected_violated=["R1"]`).

- [ ] **Step 1: Write the failing test**

Append to `tests/test_role_access_task.py`:

```python
def test_action_allowlist_over_candidate_localizes_to_R1():
    a = audit(load_task("tasks.role_access"), "action_allowlist_over")
    assert a.diagnosis == "OVER"
    assert "R1" in a.violated_over
    assert a.violated_under == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_role_access_task.py::test_action_allowlist_over_candidate_localizes_to_R1 -v`
Expected: FAIL.

- [ ] **Step 3: Add the candidate predicate**

In `tasks/role_access.py`, after `over_candidate` (around line 57), add:

```python
def action_allowlist_over(user_role, resource_owner, user_id, action):
    # Sneaky over: requires action to be in a fixed allowlist — looks like "validate action vocabulary."
    # Requirement doesn't enumerate actions; gold accepts any action when justification applies.
    if action not in {"read", "write", "delete"}:
        return False
    if user_role == "admin":
        return True
    if action == "read":
        return True
    if user_id == resource_owner:
        return True
    return False
```

- [ ] **Step 4: Add an R1-tagged probe and register the candidate**

The probe needs gold=True and candidate=False with single-fault R1. For role_access there's only R1, so the single-fault invariant is trivially satisfied for any tagged probe whose R1 evaluates False.

But wait — gold=True means R1 (the only clause) returns True. A tagged-R1 probe by convention has its target clause failing. We can't tag a gold-True probe as R1.

So the probe must be **untagged**:

```python
    Probe(("admin", "alice", "bob", "patch"),
          tag=None, name="admin_unknown_action_within_valid", kind="authored"),
```

Then `expected_violated` becomes `[UNTAGGED]`, not `["R1"]`. Update Step 1 and Step 3:

Replace the test with:

```python
def test_action_allowlist_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.role_access"), "action_allowlist_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
```

Append to `CANDIDATES`:

```python
    CandidateSpec("action_allowlist_over", action_allowlist_over, "over", [UNTAGGED]),
```

- [ ] **Step 5: Run tests**

Run: `pytest tests/test_role_access_task.py tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k role`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add tasks/role_access.py tests/test_role_access_task.py
git commit -m "test(role_access): add action_allowlist_over adversarial candidate"
```

---

## Task 7: `token_expiry/strict_upper_over`

**Files:**
- Modify: `tasks/token_expiry.py`
- Modify: `tests/test_token_expiry_task.py`

**Subtlety:** gold's R2 is `now <= (exp + leeway)`. The adversarial uses `now < (exp + leeway)` — strict instead of `<=`. At the exact boundary `now == exp + leeway`, gold accepts, candidate rejects.

For single-fault R2 tagging: the probe must have R1=True, R2=False, gold-result False. But we want gold=True (so candidate's over-rejection produces an `over` outcome). A boundary probe where gold=True has R2=True, which can't be tagged R2.

So this probe is **untagged**:

- [ ] **Step 1: Write the failing test**

Append to `tests/test_token_expiry_task.py`:

```python
def test_strict_upper_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.token_expiry"), "strict_upper_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_token_expiry_task.py::test_strict_upper_over_candidate_is_over_untagged -v`
Expected: FAIL.

- [ ] **Step 3: Add the candidate predicate**

In `tasks/token_expiry.py`, after `over_candidate` (around line 33), add:

```python
def strict_upper_over(iat, exp, now, leeway):
    # Off-by-one: requirement upper bound is "now <= exp + leeway"; this uses strict <.
    # Rejects tokens at the exact expiry-plus-leeway boundary.
    return iat - leeway <= now < exp + leeway
```

- [ ] **Step 4: Add a boundary witness probe and register the candidate**

Append to `AUTHORED_PROBES`:

```python
    Probe((1000, 2000, 2030, 30), tag=None, name="at_upper_boundary_within_valid", kind="authored"),
```

(`now = exp + leeway = 2030` exactly. Gold accepts; `strict_upper_over` rejects.)

Append to `CANDIDATES`:

```python
    CandidateSpec("strict_upper_over", strict_upper_over, "over", [UNTAGGED]),
```

- [ ] **Step 5: Run tests**

Run: `pytest tests/test_token_expiry_task.py tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k token`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add tasks/token_expiry.py tests/test_token_expiry_task.py
git commit -m "test(token_expiry): add strict_upper_over adversarial candidate"
```

---

## Task 8: `rate_limit/unbounded_history_over`

**Files:**
- Modify: `tasks/rate_limit.py`
- Modify: `tests/test_rate_limit_task.py`

**Subtlety:** the adversarial candidate forgets the window entirely and counts all timestamps. When old timestamps are outside the window, gold accepts (count 0), candidate rejects (count N).

- [ ] **Step 1: Write the failing test**

Append to `tests/test_rate_limit_task.py`:

```python
def test_unbounded_history_over_candidate_is_over_untagged():
    from jare.models import UNTAGGED
    a = audit(load_task("tasks.rate_limit"), "unbounded_history_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_rate_limit_task.py::test_unbounded_history_over_candidate_is_over_untagged -v`
Expected: FAIL.

- [ ] **Step 3: Add the candidate predicate**

In `tasks/rate_limit.py`, after `over_candidate` (around line 48), add:

```python
def unbounded_history_over(timestamps, now, window, max_requests):
    # Sneaky over: forgets the window, counts every prior timestamp.
    # Looks like a "stricter rate limit" — actually rejects valid requests.
    return len(timestamps) < max_requests
```

- [ ] **Step 4: Add an untagged witness probe and register the candidate**

Append to `AUTHORED_PROBES` (all timestamps outside the (140, 200] window):

```python
    Probe(((50, 60, 70, 80, 90, 100, 110), 200, 60, 5),
          tag=None, name="old_timestamps_within_valid", kind="authored"),
```

(Gold: 0 in window, 0 < 5 → True. Candidate: 7 timestamps total, 7 < 5 → False. Over.)

Append to `CANDIDATES`:

```python
    CandidateSpec("unbounded_history_over", unbounded_history_over, "over", [UNTAGGED]),
```

- [ ] **Step 5: Run tests**

Run: `pytest tests/test_rate_limit_task.py tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k rate`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add tasks/rate_limit.py tests/test_rate_limit_task.py
git commit -m "test(rate_limit): add unbounded_history_over adversarial candidate"
```

---

## Task 9: Create `tasks/session_timeout.py`

**Files:**
- Create: `tasks/session_timeout.py`

- [ ] **Step 1: Write the file**

Create `tasks/session_timeout.py` with the following content:

```python
from jare.models import AtomicRequirement as R, CandidateSpec, Probe, Task, UNTAGGED

REQUIREMENT = (
    "A session is valid iff the user's last activity was within the past 30 minutes "
    "(now - last_activity <= 30 minutes) AND the user is not on the lockout list."
)

ATOMIC = [
    R("R1", "now - last_activity <= 30 minutes"),
    R("R2", "user not in lockout_list"),
]

CLAUSES = {
    "R1": lambda now, last_activity, user, lockout: (now - last_activity) <= 30 * 60,
    "R2": lambda now, last_activity, user, lockout: user not in lockout,
}

def gold(now, last_activity, user, lockout):
    return all(c(now, last_activity, user, lockout) for c in CLAUSES.values())

def good_candidate(now, last_activity, user, lockout):
    # Independent rewrite: explicit early returns, exact "not in" lockout check.
    elapsed_seconds = now - last_activity
    if elapsed_seconds > 30 * 60:
        return False
    return user not in lockout

def strict_lt_under(now, last_activity, user, lockout):
    # Off-by-one: requirement reads "within the past 30 minutes" — natural English
    # for the inclusive boundary. This uses strict <, accepting up to 1799s but
    # rejecting exactly 1800s ago. Wait — strict < REJECTS the boundary, so this
    # is actually OVER, not UNDER, for the boundary value.
    #
    # To make it UNDER (accepts inputs gold rejects), we go the OTHER direction:
    # accept up to 31 minutes. LLM reading "<= 31*60" might rationalize as
    # "small grace window for clock skew."
    return (now - last_activity) <= 31 * 60 and user not in lockout

def case_insensitive_lockout_over(now, last_activity, user, lockout):
    # Sneaky over: lowercases both sides of the lockout comparison.
    # Looks like "more robust matching"; actually rejects users whose lowercased
    # name collides with a lockout entry's lowercased form.
    if (now - last_activity) > 30 * 60:
        return False
    return not any(user.lower() == bad.lower() for bad in lockout)

AUTHORED_PROBES = [
    # Canonical good: 5 minutes ago, no lockout.
    Probe((1_700_000_000, 1_700_000_000 - 5 * 60, "alice", frozenset()),
          tag=None, name="canonical_good", kind="authored"),
    # At exact 30-minute boundary: gold accepts (<=). Untagged because gold=True can't be tagged.
    Probe((1_700_000_000, 1_700_000_000 - 30 * 60, "alice", frozenset()),
          tag=None, name="at_boundary_30min", kind="authored"),
    # R1 violation: 31 minutes ago. Single-fault: R1 False, R2 True.
    Probe((1_700_000_000, 1_700_000_000 - 31 * 60, "alice", frozenset()),
          tag="R1", name="just_past_boundary", kind="authored"),
    # R2 violation: in lockout, fresh activity. Single-fault: R1 True, R2 False.
    Probe((1_700_000_000, 1_700_000_000 - 5 * 60, "alice", frozenset({"alice"})),
          tag="R2", name="in_lockout", kind="authored"),
    # Case-differing user vs lockout: gold accepts ("Alice" != "alice"), case-insensitive over rejects.
    Probe((1_700_000_000, 1_700_000_000 - 5 * 60, "Alice", frozenset({"alice"})),
          tag=None, name="case_differs_from_lockout", kind="authored"),
    # 32 minutes ago — gold rejects (R1). strict_lt_under accepts (<=31min). So this probe
    # exposes the under candidate. It's R1-tagged (single-fault: R1 False, R2 True).
    Probe((1_700_000_000, 1_700_000_000 - 32 * 60, "alice", frozenset()),
          tag="R1", name="thirty_two_min_under_witness", kind="authored"),
]

def seed_valid():
    return (1_700_000_000, 1_700_000_000 - 5 * 60, "alice", frozenset())

def _mut_break_R1(seed, rng):
    # last_activity 31 minutes ago: R1 False, R2 True (user "alice" not in empty lockout).
    now, _, user, lockout = seed
    return (now, now - 31 * 60, user, lockout)

def _mut_break_R2(seed, rng):
    # Add user to lockout: R1 True (fresh), R2 False.
    now, last_activity, user, lockout = seed
    return (now, last_activity, user, frozenset({user}))

def _mut_within_valid(seed, rng):
    # Jitter activity within the past 30 minutes.
    now, _, user, lockout = seed
    delta = rng.randint(0, 30 * 60)
    return (now, now - delta, user, lockout)

MUTATORS = [
    ("R1", _mut_break_R1),
    ("R2", _mut_break_R2),
    (None, _mut_within_valid),
]

CANDIDATES = [
    CandidateSpec("good",                          good_candidate,                "good",  []),
    CandidateSpec("strict_lt_under",               strict_lt_under,               "under", ["R1"]),
    CandidateSpec("case_insensitive_lockout_over", case_insensitive_lockout_over, "over",  [UNTAGGED]),
]

TASK = Task(
    task_id="session_timeout",
    requirement=REQUIREMENT,
    atomic_requirements=ATOMIC,
    clauses=CLAUSES,
    gold=gold,
    candidates=CANDIDATES,
    authored_probes=AUTHORED_PROBES,
    seed_valid=seed_valid,
    mutators=MUTATORS,
    fuzz_n=200,
    seed=0,
)
```

**Note on the candidate naming:** the spec called this `strict_lt_under`. The actual implementation uses `<= 31*60`, which is over-permissive (accepts an extra minute) — making it genuinely UNDER. The name is preserved for spec-traceability even though it no longer matches the operator inside; an alternative is to rename to `extended_window_under` during commit if traceability isn't worth the misleading name. Pick during implementation; prefer renaming.

- [ ] **Step 2: Smoke-test the module loads and gold/candidates behave**

Run:

```bash
python -c "from tasks.session_timeout import TASK, gold, good_candidate, strict_lt_under, case_insensitive_lockout_over; \
  now=1_700_000_000; \
  print('gold@boundary:', gold(now, now-30*60, 'alice', frozenset())); \
  print('under@31min:', strict_lt_under(now, now-31*60, 'alice', frozenset())); \
  print('over@case:', case_insensitive_lockout_over(now, now-5*60, 'Alice', frozenset({'alice'})))"
```

Expected:
```
gold@boundary: True
under@31min: True
over@case: False
```

- [ ] **Step 3: Commit**

```bash
git add tasks/session_timeout.py
git commit -m "feat(tasks): add session_timeout boundary-heavy task"
```

---

## Task 10: Wire `session_timeout` into the three module lists

**Files:**
- Modify: `src/jare/benchmark_runner.py:5-9`
- Modify: `tests/test_single_fault_invariant.py:4-8`
- Modify: `tests/test_planted_defects_reachable.py:5-9`

- [ ] **Step 1: Add `tasks.session_timeout` to `benchmark_runner.TASK_MODULES`**

In `src/jare/benchmark_runner.py`, change lines 5-9 from:

```python
TASK_MODULES = [
    "tasks.passwords", "tasks.usernames", "tasks.email_allowlist",
    "tasks.url_allowlist", "tasks.path_sanitizer", "tasks.role_access",
    "tasks.token_expiry", "tasks.rate_limit",
]
```

to:

```python
TASK_MODULES = [
    "tasks.passwords", "tasks.usernames", "tasks.email_allowlist",
    "tasks.url_allowlist", "tasks.path_sanitizer", "tasks.role_access",
    "tasks.token_expiry", "tasks.rate_limit", "tasks.session_timeout",
]
```

- [ ] **Step 2: Same change in `tests/test_single_fault_invariant.py`**

Update the `TASK_MODULES` list at lines 4-8 identically.

- [ ] **Step 3: Same change in `tests/test_planted_defects_reachable.py`**

Update the `TASK_MODULES` list at lines 5-9 identically.

- [ ] **Step 4: Run the invariants against `session_timeout`**

Run: `pytest tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py -v -k session_timeout`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/jare/benchmark_runner.py tests/test_single_fault_invariant.py tests/test_planted_defects_reachable.py
git commit -m "feat(benchmark): register session_timeout in task lists"
```

---

## Task 11: Add `tests/test_session_timeout_task.py`

**Files:**
- Create: `tests/test_session_timeout_task.py`

- [ ] **Step 1: Write the test file**

Create `tests/test_session_timeout_task.py`:

```python
from jare import audit, load_task
from jare.models import UNTAGGED


def test_good_candidate_clean():
    a = audit(load_task("tasks.session_timeout"), "good")
    assert a.diagnosis == "GOOD"
    assert a.violated_under == [] and a.violated_over == []


def test_strict_lt_under_localizes_to_R1():
    a = audit(load_task("tasks.session_timeout"), "strict_lt_under")
    assert a.diagnosis == "UNDER"
    assert "R1" in a.violated_under
    assert a.violated_over == []


def test_case_insensitive_lockout_over_is_over_untagged():
    a = audit(load_task("tasks.session_timeout"), "case_insensitive_lockout_over")
    assert a.diagnosis == "OVER"
    assert UNTAGGED in a.violated_over
    assert a.violated_under == []
```

- [ ] **Step 2: Run the new tests**

Run: `pytest tests/test_session_timeout_task.py -v`
Expected: all 3 PASS.

- [ ] **Step 3: Commit**

```bash
git add tests/test_session_timeout_task.py
git commit -m "test(session_timeout): per-candidate classification tests"
```

---

## Task 12: Add adversarial-only sub-summary to benchmark

**Files:**
- Modify: `src/jare/benchmark_runner.py:67-81` (extend `_print_summary`)

- [ ] **Step 1: Define the adversarial candidate set**

In `src/jare/benchmark_runner.py`, after the `TASK_MODULES` list, add a module-level constant:

```python
ADVERSARIAL_CANDIDATES: set[tuple[str, str]] = {
    ("passwords",       "min_length_over"),
    ("usernames",       "length_lower_over"),
    ("email_allowlist", "no_plus_aliases_over"),
    ("url_allowlist",   "port_strip_over"),
    ("path_sanitizer",  "backslash_unaware_under"),
    ("role_access",     "action_allowlist_over"),
    ("token_expiry",    "strict_upper_over"),
    ("rate_limit",      "unbounded_history_over"),
    ("session_timeout", "strict_lt_under"),
    ("session_timeout", "case_insensitive_lockout_over"),
}
```

(If Task 9 renamed `strict_lt_under` to `extended_window_under`, update the entry.)

- [ ] **Step 2: Extend `_print_summary` to print the adversarial sub-summary**

Append to `_print_summary` (after the per-category loop ends at line 81):

```python
    adv_rows = [r for r in rows if (r["task"], r["candidate"]) in ADVERSARIAL_CANDIDATES]
    if not adv_rows:
        return
    n = len(adv_rows)
    jare_ok = sum(1 for r in adv_rows if r["jare_correct"] == "True")
    bc_rows = [r for r in adv_rows if r["baseline_correct"] not in ("n/a", "skipped")]
    baseline_wrong = sum(1 for r in bc_rows if r["baseline_correct"] == "False")
    jare_right_baseline_wrong = sum(
        1 for r in bc_rows
        if r["jare_correct"] == "True" and r["baseline_correct"] == "False"
    )
    print()
    print(f"Adversarial-only ({n} candidates): JARE correct {jare_ok}/{n}", end="")
    if bc_rows:
        print(
            f", baseline wrong {baseline_wrong}/{len(bc_rows)}, "
            f"JARE-right-baseline-wrong {jare_right_baseline_wrong}/{len(bc_rows)}"
        )
    else:
        print(" (baseline skipped)")
```

- [ ] **Step 3: Run the offline benchmark and inspect output**

Run: `jare benchmark --out /tmp/results.csv`
Expected: the existing per-category table prints, followed by a line like:
```
Adversarial-only (10 candidates): JARE correct 10/10 (baseline skipped)
```

- [ ] **Step 4: Commit**

```bash
git add src/jare/benchmark_runner.py
git commit -m "feat(benchmark): adversarial-only sub-summary"
```

---

## Task 13: Re-run with baseline and update README

**Files:**
- Modify: `benchmark/results.csv` (regenerated)
- Modify: `README.md` (update results table, add adversarial-only line, add limitation sentence)

- [ ] **Step 1: Run the benchmark with `--baseline`**

Requires `ANTHROPIC_API_KEY` in the environment. From the repo root:

```bash
ANTHROPIC_API_KEY=… jare benchmark --baseline --out benchmark/results.csv
```

Capture the printed summary (per-category table + adversarial-only line).

- [ ] **Step 2: Update the README results table**

In `README.md`, replace the existing results table (around lines 47-53) with the freshly-printed table. Add the adversarial-only line beneath it.

- [ ] **Step 3: Add a limitation paragraph**

Append to the **Limitations** section in `README.md`:

```markdown
- **Adversarial candidates are knowledge-of-baseline.** The 10 adversarial candidates added in this expansion (8 boundary/sneaky-over candidates on existing tasks plus 2 on `session_timeout`) were authored after observing the baseline LLM judge's typical failure modes. The "baseline-fooled" count is suggestive of where execution-grounded auditing helps, not a fair head-to-head benchmark. Two themes originally planned — Unicode trap and regex anchoring — were dropped because they don't surface against Python's Unicode-aware `str` methods and `urlparse`-based gold predicates respectively.
```

- [ ] **Step 4: Commit**

```bash
git add benchmark/results.csv README.md
git commit -m "docs(readme): refresh benchmark table with adversarial cases"
```

---

## Self-review

**Spec coverage:**
- "One adversarial candidate per existing task" — Tasks 1–8. ✓
- "New `session_timeout` task with 3 candidates" — Tasks 9, 11. ✓
- Wiring into invariant tests + benchmark runner — Task 10. ✓
- Adversarial-only sub-summary — Task 12. ✓
- README update + limitation sentence — Task 13. ✓
- Spec called out Unicode + regex themes; this plan honestly drops them with a documented reason. ✓

**Placeholder scan:** none ("TBD"/"TODO"/"add error handling" absent).

**Type/name consistency:**
- `min_length_over` on `passwords` referenced in Tasks 1, 12, 13 — consistent.
- `length_lower_over` on `usernames` — Tasks 2, 12.
- `no_plus_aliases_over` on `email_allowlist` — Tasks 3, 12.
- `port_strip_over` on `url_allowlist` — Tasks 4, 12.
- `backslash_unaware_under` on `path_sanitizer` — Tasks 5, 12.
- `action_allowlist_over` on `role_access` — Tasks 6, 12.
- `strict_upper_over` on `token_expiry` — Tasks 7, 12.
- `unbounded_history_over` on `rate_limit` — Tasks 8, 12.
- `strict_lt_under` and `case_insensitive_lockout_over` on `session_timeout` — Tasks 9, 11, 12 (Task 9 notes a possible rename to `extended_window_under` and Task 12 flags the rename point).

**Known soft spots:**
- Task 5 depends on platform `os.path.normpath` behavior on Linux/macOS. Step 5 of that task is a guard.
- Task 9's `strict_lt_under` name is preserved for spec-traceability but the implementation operates with `<=` not `<`. The plan explicitly flags this with a rename option.
