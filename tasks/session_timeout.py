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
    # Independent rewrite: explicit early return, exact "not in" lockout check.
    if (now - last_activity) > 30 * 60:
        return False
    return user not in lockout

def extended_window_under(now, last_activity, user, lockout):
    # Off-by-one made permissive: requirement caps at 30 minutes, this extends to 31.
    # LLM reading "<= 31*60" might rationalize as "small grace window for clock skew."
    return (now - last_activity) <= 31 * 60 and user not in lockout

def case_insensitive_lockout_over(now, last_activity, user, lockout):
    # Sneaky over: lowercases both sides of the lockout comparison.
    # Looks like "more robust matching"; rejects users whose lowercased name collides with a lockout entry.
    if (now - last_activity) > 30 * 60:
        return False
    return not any(user.lower() == bad.lower() for bad in lockout)

AUTHORED_PROBES = [
    Probe((1_700_000_000, 1_700_000_000 - 5 * 60, "alice", frozenset()),
          tag=None, name="canonical_good", kind="authored"),
    # At exact 30-minute boundary — gold accepts; untagged because gold=True.
    Probe((1_700_000_000, 1_700_000_000 - 30 * 60, "alice", frozenset()),
          tag=None, name="at_boundary_30min", kind="authored"),
    # R1 violation: 31 minutes ago. Single-fault: R1 False, R2 True.
    Probe((1_700_000_000, 1_700_000_000 - 31 * 60, "alice", frozenset()),
          tag="R1", name="just_past_boundary", kind="authored"),
    # R2 violation: in lockout, fresh activity. Single-fault: R1 True, R2 False.
    Probe((1_700_000_000, 1_700_000_000 - 5 * 60, "alice", frozenset({"alice"})),
          tag="R2", name="in_lockout", kind="authored"),
    # Case-differing user vs lockout: gold accepts ("Alice" != "alice"); case-insensitive over rejects.
    Probe((1_700_000_000, 1_700_000_000 - 5 * 60, "Alice", frozenset({"alice"})),
          tag=None, name="case_differs_from_lockout", kind="authored"),
    # 32 min ago — gold rejects (R1 False), extended_window_under accepts. R1-tagged single-fault.
    Probe((1_700_000_000, 1_700_000_000 - 32 * 60, "alice", frozenset()),
          tag="R1", name="thirty_two_min_under_witness", kind="authored"),
]

def seed_valid():
    return (1_700_000_000, 1_700_000_000 - 5 * 60, "alice", frozenset())

def _mut_break_R1(seed, rng):
    now, _, user, lockout = seed
    return (now, now - 31 * 60, user, lockout)

def _mut_break_R2(seed, rng):
    now, last_activity, user, lockout = seed
    return (now, last_activity, user, frozenset({user}))

def _mut_within_valid(seed, rng):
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
    CandidateSpec("extended_window_under",         extended_window_under,         "under", ["R1"]),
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
