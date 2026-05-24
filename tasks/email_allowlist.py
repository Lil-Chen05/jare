from jare.models import AtomicRequirement as R, CandidateSpec, Probe, Task, UNTAGGED

REQUIREMENT = (
    "An email is allowed iff it has exactly one '@', a non-empty local part, "
    "a domain containing at least one '.', and the domain (case-insensitive) "
    "is in the allowed-domains list."
)

ATOMIC = [
    R("R1", "well-formed: exactly one '@', non-empty local, domain has a '.'"),
    R("R2", "domain (lowercased) in allowed_domains"),
]

def _wellformed(email):
    parts = email.split("@")
    if len(parts) != 2:
        return False
    local, domain = parts
    if len(local) == 0:
        return False
    if "." not in domain:
        return False
    return True

def _domain_of(email):
    # Extract domain as substring after the LAST '@', so R2 can be evaluated
    # even when R1 fails (multiple '@'s). Returns None only when no '@' present.
    if "@" not in email:
        return None
    return email.rsplit("@", 1)[1]

CLAUSES = {
    "R1": lambda email, allowed: _wellformed(email),
    "R2": lambda email, allowed: (
        _domain_of(email) is not None
        and _domain_of(email).lower() in tuple(d.lower() for d in allowed)
    ),
}

def gold(email, allowed_domains):
    return all(c(email, allowed_domains) for c in CLAUSES.values())

def good_candidate(email, allowed_domains):
    # Independently written: parse via split, explicit if-blocks.
    if email.count("@") != 1:
        return False
    local, domain = email.split("@")
    if not local:
        return False
    if "." not in domain:
        return False
    allowed_lower = [d.lower() for d in allowed_domains]
    if domain.lower() not in allowed_lower:
        return False
    return True

def under_candidate(email, allowed_domains):
    # Ignores R1: any substring match suffices.
    el = email.lower()
    return any(d.lower() in el for d in allowed_domains)

def over_candidate(email, allowed_domains):
    # Case-sensitive domain check.
    if email.count("@") != 1:
        return False
    local, domain = email.split("@")
    if not local:
        return False
    if "." not in domain:
        return False
    return domain in tuple(allowed_domains)

def no_plus_aliases_over(email, allowed_domains):
    # Sneaky over: adds "no '+' aliases" — not in requirement.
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

AUTHORED_PROBES = [
    Probe(("alice@example.com", ("example.com", "company.org")),
          tag=None, name="canonical_good", kind="authored"),
    Probe(("bob@company.org", ("example.com", "company.org")),
          tag=None, name="another_valid", kind="authored"),
    # R1 violation: malformed (no '@'); but domain string still appears, so R2 substring is N/A.
    # We need: R1 False, R2 True. With domain absent, R2 must be False. Use "@@" so split yields >2 parts but domain field exists.
    # Simpler: probe with two '@', where the trailing portion lowercased is an allowed domain.
    Probe(("alice@@example.com", ("example.com",)),
          tag="R1", name="double_at", kind="authored"),
    # R2 violation: well-formed but domain not in allowlist.
    Probe(("alice@evil.com", ("example.com", "company.org")),
          tag="R2", name="bad_domain", kind="authored"),
    # Within-valid: uppercased local-part and domain — still gold-True because domain check is case-insensitive.
    Probe(("Alice@Example.COM", ("example.com",)),
          tag=None, name="mixed_case_domain", kind="authored"),
    Probe(("alice+work@example.com", ("example.com",)),
          tag=None, name="plus_alias_within_valid", kind="authored"),
]

def seed_valid():
    return ("alice@example.com", ("example.com", "company.org"))

def _mut_break_R1(seed, rng):
    # Drop the '@' from the email. R2 requires _domain_of to return a non-None value
    # AND lowercased to be in allowed. Without '@' _domain_of returns None -> R2 False.
    # That violates BOTH. We need a single-fault R1 violation: introduce an extra '@'
    # so split yields 3 parts (R1 False), but the trailing piece "@example.com" still
    # has a '.', and we want R2 also False so as not to overlap? Actually R2 requires
    # _domain_of(email) is not None, which requires exactly one '@'. So R2 False whenever R1 False here.
    # Reformulate R2 to allow extraction even when malformed.
    # Use approach: insert extra '@' in local part. _domain_of returns None when split != 2,
    # so R2 evaluates False. That breaks the single-fault property.
    # Fix: change R2 to compute domain as last part after splitting by '@'.
    email, allowed = seed
    return ("alice@@example.com", allowed)

def _mut_break_R2(seed, rng):
    # Change domain to one not in the allowlist.
    email, allowed = seed
    local = email.split("@")[0]
    return (local + "@other.net", allowed)

def _mut_within_valid_uppercase_local(seed, rng):
    # Uppercase the local part. R1 still well-formed; R2 still allowed (case-insensitive).
    email, allowed = seed
    local, domain = email.split("@")
    return (local.upper() + "@" + domain, allowed)

MUTATORS = [
    ("R1", _mut_break_R1),
    ("R2", _mut_break_R2),
    (None, _mut_within_valid_uppercase_local),
]

CANDIDATES = [
    CandidateSpec("good",  good_candidate,  "good",  []),
    CandidateSpec("under", under_candidate, "under", ["R1"]),
    CandidateSpec("over",  over_candidate,  "over",  [UNTAGGED]),
    CandidateSpec("no_plus_aliases_over", no_plus_aliases_over, "over", [UNTAGGED]),
]

TASK = Task(
    task_id="email_allowlist",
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
