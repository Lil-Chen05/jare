from jare.models import AtomicRequirement as R, CandidateSpec, Probe, Task, UNTAGGED

REQUIREMENT = (
    "A token is valid iff (iat - leeway) <= now <= (exp + leeway), where leeway "
    "is a small grace window (default 30 seconds)."
)

ATOMIC = [
    R("R1", "iat - leeway <= now (token not from the future)"),
    R("R2", "now <= exp + leeway (token not expired)"),
]

CLAUSES = {
    "R1": lambda iat, exp, now, leeway: (iat - leeway) <= now,
    "R2": lambda iat, exp, now, leeway: now <= (exp + leeway),
}

def gold(iat, exp, now, leeway):
    return all(c(iat, exp, now, leeway) for c in CLAUSES.values())

def good_candidate(iat, exp, now, leeway):
    # Independent: explicit boolean.
    in_lower_window = now >= iat - leeway
    in_upper_window = now <= exp + leeway
    return in_lower_window and in_upper_window

def under_candidate(iat, exp, now, leeway):
    # Ignores iat entirely (accepts future-dated tokens).
    return now <= exp + leeway

def over_candidate(iat, exp, now, leeway):
    # Same bounds but with leeway forced to zero (rejects tokens within the grace window).
    return iat <= now <= exp

def strict_upper_over(iat, exp, now, leeway):
    # Off-by-one: requirement upper bound is "now <= exp + leeway"; this uses strict <.
    return iat - leeway <= now < exp + leeway

AUTHORED_PROBES = [
    Probe((1000, 2000, 1500, 30), tag=None, name="canonical_good", kind="authored"),
    Probe((1000, 2000, 1000, 30), tag=None, name="at_iat", kind="authored"),
    # R1 violation: now < iat - leeway. R2 still True (now <= exp + leeway).
    Probe((1000, 2000, 900, 30),  tag="R1", name="too_early", kind="authored"),
    # R2 violation: now > exp + leeway. R1 still True (now >= iat - leeway).
    Probe((1000, 2000, 2100, 30), tag="R2", name="too_late", kind="authored"),
    # Within-valid that exercises over_candidate's no-leeway constraint:
    # now = iat - 10, so iat - leeway = 970 <= now = 990 (R1 True) but over_candidate's
    # strict iat <= now is 1000 <= 990 = False.
    Probe((1000, 2000, 990, 30),  tag=None, name="within_leeway_lower", kind="authored"),
    # Symmetric within-valid: now slightly past exp but within leeway.
    Probe((1000, 2000, 2010, 30), tag=None, name="within_leeway_upper", kind="authored"),
    Probe((1000, 2000, 2030, 30), tag=None, name="at_upper_boundary_within_valid", kind="authored"),
]

def seed_valid():
    return (1000, 2000, 1500, 30)

def _mut_break_R1(seed, rng):
    iat, exp, now, leeway = seed
    # now = iat - leeway - 1: R1 False, R2 True (now < exp + leeway).
    return (iat, exp, iat - leeway - 1, leeway)

def _mut_break_R2(seed, rng):
    iat, exp, now, leeway = seed
    # now = exp + leeway + 1: R2 False, R1 True.
    return (iat, exp, exp + leeway + 1, leeway)

def _mut_within_valid(seed, rng):
    iat, exp, now, leeway = seed
    new_now = rng.randint(iat - leeway, exp + leeway)
    return (iat, exp, new_now, leeway)

MUTATORS = [
    ("R1", _mut_break_R1),
    ("R2", _mut_break_R2),
    (None, _mut_within_valid),
]

CANDIDATES = [
    CandidateSpec("good",  good_candidate,  "good",  []),
    CandidateSpec("under", under_candidate, "under", ["R1"]),
    CandidateSpec("over",  over_candidate,  "over",  [UNTAGGED]),
    CandidateSpec("strict_upper_over", strict_upper_over, "over", [UNTAGGED]),
]

TASK = Task(
    task_id="token_expiry",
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
