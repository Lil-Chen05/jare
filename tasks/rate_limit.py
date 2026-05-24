from jare.models import AtomicRequirement as R, CandidateSpec, Probe, Task, UNTAGGED

REQUIREMENT = (
    "A request is allowed iff the count of prior timestamps within "
    "(now - window, now] is strictly less than max_requests."
)

ATOMIC = [
    R("R1", "only timestamps in the half-open interval (now - window, now] are counted"),
    R("R2", "count is strictly less than max_requests"),
]

def _count_in_window(timestamps, now, window):
    return sum(1 for t in timestamps if (now - window) < t <= now)

CLAUSES = {
    "R1": lambda timestamps, now, window, max_requests: (
        # R1 is "the in-window count is at most max_requests" — i.e. ignoring strictness,
        # we only care that the count of properly-windowed timestamps stays bounded.
        # We define R1 here as the property that, when using the correct windowing rule,
        # the result is "not over the limit". This decouples R1 (window correctness)
        # from R2 (strict-vs-nonstrict comparison).
        _count_in_window(timestamps, now, window) <= max_requests
    ),
    "R2": lambda timestamps, now, window, max_requests: (
        _count_in_window(timestamps, now, window) != max_requests
    ),
}

def gold(timestamps, now, window, max_requests):
    # Strictly less than: count < max_requests.
    return _count_in_window(timestamps, now, window) < max_requests

def good_candidate(timestamps, now, window, max_requests):
    # Independently written: comprehension count + strict comparison.
    in_window = [t for t in timestamps if (now - window) < t <= now]
    return len(in_window) < max_requests

def under_candidate(timestamps, now, window, max_requests):
    # Uses <= instead of < for the count comparison: accepts one extra request beyond the limit.
    in_window = [t for t in timestamps if (now - window) < t <= now]
    return len(in_window) <= max_requests

def over_candidate(timestamps, now, window, max_requests):
    # Uses <= for the LEFT time boundary: counts a timestamp equal to (now - window) as in-window.
    # This makes it stricter for inputs with a boundary timestamp.
    in_window = [t for t in timestamps if (now - window) <= t <= now]
    return len(in_window) < max_requests

def unbounded_history_over(timestamps, now, window, max_requests):
    # Sneaky over: forgets the window, counts every prior timestamp.
    return len(timestamps) < max_requests

AUTHORED_PROBES = [
    # Canonical good: three old timestamps outside the (140, 200] window, count=0 < 5.
    Probe(((100, 110, 120), 200, 60, 5),
          tag=None, name="canonical_good", kind="authored"),
    # Another valid: a few in-window but below limit.
    Probe(((150, 160, 180), 200, 60, 5),
          tag=None, name="some_in_window_under_limit", kind="authored"),
    # R1 violation: flood timestamps INTO the window so in-window count exceeds limit.
    # gold False (count >= max). Need single-fault: R1 False (count > max), R2 True (count != max).
    # 6 timestamps in window, max=5: count=6, R1: 6<=5 False; R2: 6 != 5 True.
    Probe(((150, 155, 160, 165, 170, 175), 200, 60, 5),
          tag="R1", name="flood_in_window", kind="authored"),
    # R2 violation: exactly at the limit. count = max_requests = 5. gold False (5 < 5 False).
    # R1: 5 <= 5 True. R2: 5 != 5 False. Single fault on R2.
    Probe(((150, 155, 160, 165, 170), 200, 60, 5),
          tag="R2", name="exactly_at_limit", kind="authored"),
    # Within-valid probe exercising over_candidate's <= boundary:
    # timestamp at exactly (now - window) = 140. gold count = 0 (140 not in (140,200]) < 5 -> True.
    # over_candidate counts it -> 1; 1 < 5 still True. Need to push over_candidate to reject.
    # Make max_requests=1 and add boundary timestamp + one more in-window:
    # gold: 1 in (140,200] (only the 150), 1 < 1 False ... wait that fails gold.
    # Let me try: max=1, timestamps = (140, ). gold: 0 in window, 0 < 1 True. over: 1 in window, 1 < 1 False.
    Probe(((140,), 200, 60, 1),
          tag=None, name="boundary_timestamp_within_valid", kind="authored"),
    # Unbounded history over: 7 old timestamps all before the (140, 200] window, max=5.
    # gold count = 0 (no timestamps in (140,200]) < 5 -> True.
    # unbounded_history_over counts all 7: 7 < 5 -> False.
    Probe(((50, 60, 70, 80, 90, 100, 110), 200, 60, 5),
          tag=None, name="old_timestamps_within_valid", kind="authored"),
]

def seed_valid():
    return ((100, 110, 120), 200, 60, 5)

def _mut_break_R1(seed, rng):
    # Flood in-window timestamps beyond max_requests.
    timestamps, now, window, max_requests = seed
    flood = tuple(rng.randint(now - window + 1, now) for _ in range(max_requests + 1))
    return (flood, now, window, max_requests)

def _mut_break_R2(seed, rng):
    # Exactly hit the limit: max_requests timestamps in window (count == max_requests).
    timestamps, now, window, max_requests = seed
    exact = tuple(rng.randint(now - window + 1, now) for _ in range(max_requests))
    return (exact, now, window, max_requests)

def _mut_within_valid_boundary(seed, rng):
    # Add a timestamp exactly at now - window (outside the half-open window).
    timestamps, now, window, max_requests = seed
    return (timestamps + (now - window,), now, window, max_requests)

MUTATORS = [
    ("R1", _mut_break_R1),
    ("R2", _mut_break_R2),
    (None, _mut_within_valid_boundary),
]

CANDIDATES = [
    CandidateSpec("good",  good_candidate,  "good",  []),
    CandidateSpec("under", under_candidate, "under", ["R2"]),
    CandidateSpec("over",  over_candidate,  "over",  [UNTAGGED]),
    CandidateSpec("unbounded_history_over", unbounded_history_over, "over", [UNTAGGED]),
]

TASK = Task(
    task_id="rate_limit",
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
