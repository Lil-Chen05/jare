import re
import string
from jare.models import AtomicRequirement as R, CandidateSpec, Probe, Task, UNTAGGED

REQUIREMENT = (
    "A valid username is 3-20 characters, contains only letters, digits, and "
    "underscores, and does not start with a digit."
)

ATOMIC = [
    R("R1", "length in [3, 20]"),
    R("R2", "only letters, digits, and underscores"),
    R("R3", "first character is not a digit"),
]

# R3 only applies when the string is non-empty. Empty string fails R1 only.
CLAUSES = {
    "R1": lambda u: 3 <= len(u) <= 20,
    "R2": lambda u: len(u) > 0 and all(c.isalnum() or c == "_" for c in u),
    "R3": lambda u: len(u) > 0 and not u[0].isdigit(),
}

def gold(username):
    return all(c(username) for c in CLAUSES.values())

_GOOD_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{2,19}$")
def good_candidate(username):
    return bool(_GOOD_RE.match(username))

def under_candidate(username):
    # Enforces R1 and R2, ignores R3 (accepts usernames starting with a digit).
    if not (3 <= len(username) <= 20):
        return False
    return all(c.isalnum() or c == "_" for c in username)

def over_candidate(username):
    # Gold plus extra: rejects underscores entirely.
    return gold(username) and "_" not in username

def length_lower_over(username):
    # Off-by-one: requirement says "3-20 characters"; this uses strict > 3.
    if not (len(username) > 3 and len(username) <= 20):
        return False
    if not all(c.isalnum() or c == "_" for c in username):
        return False
    return not username[0].isdigit()

AUTHORED_PROBES = [
    Probe(("alice_42",),         tag=None, name="canonical_good",     kind="authored"),
    Probe(("Bob123",),           tag=None, name="another_valid",      kind="authored"),
    Probe(("ab",),               tag="R1", name="too_short",          kind="authored"),
    Probe(("alice!42",),         tag="R2", name="bad_char",           kind="authored"),
    Probe(("4alice_42",),        tag="R3", name="starts_with_digit",  kind="authored"),
    Probe(("user_name",),        tag=None, name="has_underscore",     kind="authored"),
    Probe(("abc",),              tag=None, name="exact_min_length_username", kind="authored"),
]

def seed_valid():
    return ("alice_42",)

def _mut_break_R1(seed, rng):
    # Truncate to length 2; preserves only-alnum-or-underscore (R2) and starts-with-letter (R3).
    (u,) = seed
    return ("ab",)

def _mut_break_R2(seed, rng):
    # Replace one middle char with '!'. Seed "alice_42" len=8, idx 1..6 keeps first char a letter.
    (u,) = seed
    i = rng.randint(1, len(u) - 1)
    return (u[:i] + "!" + u[i + 1:],)

def _mut_break_R3(seed, rng):
    # Prepend a digit; length grows by 1, still in range, still only alnum+underscore.
    (u,) = seed
    return ("7" + u,)

def _mut_pick_other_valid_username(seed, rng):
    # Random valid username (length 3-20, first char letter/underscore, rest alnum/underscore).
    n = rng.randint(3, 20)
    head = rng.choice(string.ascii_letters + "_")
    tail = "".join(rng.choice(string.ascii_letters + string.digits + "_") for _ in range(n - 1))
    return (head + tail,)

MUTATORS = [
    ("R1", _mut_break_R1),
    ("R2", _mut_break_R2),
    ("R3", _mut_break_R3),
    (None, _mut_pick_other_valid_username),
]

CANDIDATES = [
    CandidateSpec("good",  good_candidate,  "good",  []),
    CandidateSpec("under", under_candidate, "under", ["R3"]),
    CandidateSpec("over",  over_candidate,  "over",  [UNTAGGED]),
    CandidateSpec("length_lower_over", length_lower_over, "over", [UNTAGGED]),
]

TASK = Task(
    task_id="usernames",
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
