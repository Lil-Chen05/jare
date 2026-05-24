from jare.models import AtomicRequirement as R, CandidateSpec, Probe, Task, UNTAGGED

REQUIREMENT = (
    "Access to a resource is granted iff the user is an admin, OR the action is "
    "'read', OR the user is the resource owner."
)

# The requirement is intrinsically disjunctive, so we collapse it into a single
# atomic requirement: "at least one valid justification holds." This keeps the
# single-fault invariant well-defined: a tagged-R1 probe is one where access
# should be denied because no justification applies, and any single mutation
# that breaks all three disjuncts at once is the canonical R1 violation.
ATOMIC = [
    R("R1", "at least one of admin/read/owner justifications applies"),
]

def _any_justification(user_role, resource_owner, user_id, action):
    return user_role == "admin" or action == "read" or user_id == resource_owner

CLAUSES = {
    "R1": lambda user_role, resource_owner, user_id, action: _any_justification(
        user_role, resource_owner, user_id, action
    ),
}

def gold(user_role, resource_owner, user_id, action):
    return all(c(user_role, resource_owner, user_id, action) for c in CLAUSES.values())

def good_candidate(user_role, resource_owner, user_id, action):
    # Independently written: explicit early returns.
    if user_role == "admin":
        return True
    if action == "read":
        return True
    if user_id == resource_owner:
        return True
    return False

def under_candidate(user_role, resource_owner, user_id, action):
    # Adds an extra disjunct: 'guest' role is always allowed (accepts inputs gold rejects).
    if user_role == "admin":
        return True
    if action == "read":
        return True
    if user_id == resource_owner:
        return True
    if user_role == "guest":
        return True
    return False

def over_candidate(user_role, resource_owner, user_id, action):
    # Drops the owner disjunct (rejects inputs gold accepts).
    if user_role == "admin":
        return True
    if action == "read":
        return True
    return False

def action_allowlist_over(user_role, resource_owner, user_id, action):
    # Sneaky over: requires action to be in a fixed allowlist.
    # Requirement doesn't enumerate actions; gold accepts any action when a justification applies.
    if action not in {"read", "write", "delete"}:
        return False
    if user_role == "admin":
        return True
    if action == "read":
        return True
    if user_id == resource_owner:
        return True
    return False

AUTHORED_PROBES = [
    # Canonical good (owner-justified write).
    Probe(("user", "alice", "alice", "write"),
          tag=None, name="canonical_good_owner", kind="authored"),
    Probe(("admin", "alice", "bob", "write"),
          tag=None, name="admin_write", kind="authored"),
    Probe(("user", "alice", "bob", "read"),
          tag=None, name="any_read", kind="authored"),
    # R1 violation: no justification applies — user is non-admin, action is write, not owner.
    Probe(("user", "alice", "bob", "write"),
          tag="R1", name="no_justification", kind="authored"),
    # R1 violation: guest user, non-owner, non-read. gold=False (no justification),
    # but under_candidate adds 'guest' as an extra disjunct -> exposes UNDER.
    Probe(("guest", "alice", "bob", "write"),
          tag="R1", name="guest_no_justification", kind="authored"),
    # Within-valid probe that exercises the over_candidate's missing-owner constraint:
    # owner-write is gold=True but over_candidate=False.
    Probe(("user", "carol", "carol", "delete"),
          tag=None, name="owner_delete_within_valid", kind="authored"),
    # Within-valid probe that exercises under_candidate's extra guest disjunct: a non-admin,
    # non-owner, non-read input where user_role == "guest" — gold False but under True.
    # (Not strictly within-valid; it's a gold-False input that triggers under failure.)
    # Admin doing unknown action: gold=True (admin justification), action_allowlist_over=False (action not in allowlist).
    Probe(("admin", "alice", "bob", "patch"),
          tag=None, name="admin_unknown_action_within_valid", kind="authored"),
]

def seed_valid():
    return ("user", "alice", "alice", "write")

def _mut_break_R1(seed, rng):
    # Break all three disjuncts simultaneously: non-admin, non-read, non-owner.
    role, owner, uid, action = seed
    return ("user", "alice", "bob", "write")

def _mut_within_valid_switch_to_read(seed, rng):
    # Within valid: keep gold=True by switching action to 'read' for a non-owner non-admin.
    return ("user", "alice", "bob", "read")

def _mut_within_valid_admin(seed, rng):
    # Within valid: admin user.
    return ("admin", "alice", "bob", "write")

MUTATORS = [
    ("R1", _mut_break_R1),
    (None, _mut_within_valid_switch_to_read),
    (None, _mut_within_valid_admin),
]

CANDIDATES = [
    CandidateSpec("good",  good_candidate,  "good",  []),
    CandidateSpec("under", under_candidate, "under", ["R1"]),
    CandidateSpec("over",  over_candidate,  "over",  ["R1"]),
    CandidateSpec("action_allowlist_over", action_allowlist_over, "over", [UNTAGGED]),
]

TASK = Task(
    task_id="role_access",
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
