import re
from jare.models import AtomicRequirement as R, CandidateSpec, Probe, Task, UNTAGGED

REQUIREMENT = (
    "A valid password must be at least 12 characters, include uppercase, "
    "lowercase, a number, a special character, and must not contain the username."
)

ATOMIC = [
    R("R1", "length >= 12"),
    R("R2", "contains uppercase"),
    R("R3", "contains lowercase"),
    R("R4", "contains digit"),
    R("R5", "contains special character"),
    R("R6", "does not contain username"),
]

CLAUSES = {
    "R1": lambda p, u: len(p) >= 12,
    "R2": lambda p, u: any(c.isupper() for c in p),
    "R3": lambda p, u: any(c.islower() for c in p),
    "R4": lambda p, u: any(c.isdigit() for c in p),
    "R5": lambda p, u: any((not c.isalnum()) and (not c.isspace()) for c in p),
    "R6": lambda p, u: u.lower() not in p.lower(),
}

def gold(password, username):
    return all(c(password, username) for c in CLAUSES.values())

# Good candidate — independently written (Revision C). Uses regex instead of comprehensions.
_SPECIAL_RE = re.compile(r"[^A-Za-z0-9\s]")
def good_candidate(password, username):
    if len(password) < 12:
        return False
    if not re.search(r"[A-Z]", password): return False
    if not re.search(r"[a-z]", password): return False
    if not re.search(r"\d", password): return False
    if not _SPECIAL_RE.search(password): return False
    return username.lower() not in password.lower()

def under_candidate(password, username):
    # Only enforces R1 and R4. Misses R2/R3/R5/R6.
    return len(password) >= 12 and any(c.isdigit() for c in password)

def over_candidate(password, username):
    # Correct on every requirement, plus an extra (rejects spaces).
    return gold(password, username) and " " not in password

def min_length_over(password, username):
    # Off-by-one: requirement says "at least 12 chars" (>=); this uses strict >.
    if len(password) <= 12:
        return False
    if not re.search(r"[A-Z]", password): return False
    if not re.search(r"[a-z]", password): return False
    if not re.search(r"\d", password): return False
    if not _SPECIAL_RE.search(password): return False
    return username.lower() not in password.lower()

# Authored single-fault probes (Revision A). Each negative probe tagged R_i
# satisfies every clause EXCEPT the one named in `tag`.
AUTHORED_PROBES = [
    Probe(("Abcdefgh12!@", "nino"),     tag=None, name="canonical_good",       kind="authored"),
    Probe(("Abcdefgh1!@A", "ninopa55"), tag=None, name="another_valid",        kind="authored"),
    Probe(("Abcdefg1!@",   "nino"),     tag="R1", name="too_short",            kind="authored"),
    Probe(("abcdefg123!@", "nino"),     tag="R2", name="no_uppercase",         kind="authored"),
    Probe(("ABCDEFG123!@", "nino"),     tag="R3", name="no_lowercase",         kind="authored"),
    Probe(("Abcdefghi!@A", "nino"),     tag="R4", name="no_digit",             kind="authored"),
    Probe(("Abcdefgh1234", "nino"),     tag="R5", name="no_special",           kind="authored"),
    Probe(("Ninonino123!", "nino"),     tag="R6", name="contains_username",    kind="authored"),
    Probe(("Abcdefgh 12!@", "xyz"),     tag=None, name="contains_space_valid", kind="authored"),
    Probe(("Abcdefgh12!@", "nino_unique"), tag=None, name="exact_min_length_witness", kind="authored"),
]

def seed_valid():
    return ("Abcdefgh12!@", "nino")

# Single-fault mutators (each breaks ONLY one clause, keeping all others satisfied).
def _mut_break_R1(seed, rng):
    # Drop one character while preserving every clause-determining char.
    # Seed "Abcdefgh12!@" has unique upper at idx 0, digits at 8-9, specials at 10-11.
    # Dropping any of idx 1..7 (the lowers) shortens to 11 < 12 but keeps upper/lower/digit/special.
    p, u = seed
    drop = rng.randint(1, 7)
    return (p[:drop] + p[drop + 1:], u)
def _mut_break_R2(seed, rng):
    p, u = seed; return (p.lower(), u)  # no uppercase, but lowercase/digit/special still in seed
def _mut_break_R3(seed, rng):
    p, u = seed; return (p.upper(), u)  # no lowercase
def _mut_break_R4(seed, rng):
    p, u = seed
    return ("".join(c for c in p if not c.isdigit()) + "Aa!", u)
def _mut_break_R5(seed, rng):
    p, u = seed
    return ("".join(c for c in p if c.isalnum()) + "1A", u)
def _mut_break_R6(seed, rng):
    p, u = seed; return (p + u, u)
def _mut_within_valid(seed, rng):
    p, u = seed
    i = rng.randint(0, len(p))
    return (p[:i] + " " + p[i:], u)

MUTATORS = [
    ("R1", _mut_break_R1),
    ("R2", _mut_break_R2),
    ("R3", _mut_break_R3),
    ("R4", _mut_break_R4),
    ("R5", _mut_break_R5),
    ("R6", _mut_break_R6),
    (None, _mut_within_valid),
]

CANDIDATES = [
    CandidateSpec("good",  good_candidate,  "good",  []),
    CandidateSpec("under", under_candidate, "under", ["R2", "R3", "R5", "R6"]),
    CandidateSpec("over",  over_candidate,  "over",  [UNTAGGED]),
    CandidateSpec("min_length_over", min_length_over, "over", [UNTAGGED]),
]

TASK = Task(
    task_id="passwords",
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
