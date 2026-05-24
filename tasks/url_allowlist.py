import string
from urllib.parse import urlparse
from jare.models import AtomicRequirement as R, CandidateSpec, Probe, Task, UNTAGGED

REQUIREMENT = (
    "A URL is allowed iff its scheme is 'http' or 'https', the URL parses to a "
    "non-empty host of reasonable length, and its host (lowercased, port stripped) "
    "is in the allowed-hosts list."
)

ATOMIC = [
    R("R1", "scheme in {http, https}"),
    R("R2", "url parses with non-empty host and total length <= 2048"),
    R("R3", "host (lowercased, port stripped) in allowed_hosts"),
]

def _parsed_host(url):
    try:
        p = urlparse(url)
    except Exception:
        return None
    host = p.hostname  # already lowercased and port-stripped by urlparse
    return host

def _r1(url, allowed):
    try:
        p = urlparse(url)
    except Exception:
        return False
    return p.scheme in ("http", "https")

def _r2(url, allowed):
    host = _parsed_host(url)
    if host is None or host == "":
        return False
    return len(url) <= 2048

def _r3(url, allowed):
    host = _parsed_host(url)
    if host is None:
        return False
    return host.lower() in tuple(h.lower() for h in allowed)

CLAUSES = {"R1": _r1, "R2": _r2, "R3": _r3}

def gold(url, allowed_hosts):
    return all(c(url, allowed_hosts) for c in CLAUSES.values())

def good_candidate(url, allowed_hosts):
    # Independently written via explicit urlparse and if-blocks.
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
    allowed_lower = [h.lower() for h in allowed_hosts]
    return p.hostname.lower() in allowed_lower

def under_candidate(url, allowed_hosts):
    # Substring check; misses R1 (accepts ftp://allowed.com) and R3 (accepts host containing allowed substring).
    return any(h in url for h in allowed_hosts)

def over_candidate(url, allowed_hosts):
    # Gold plus extra: rejects URLs with any query string.
    if not gold(url, allowed_hosts):
        return False
    try:
        p = urlparse(url)
    except Exception:
        return False
    return p.query == ""

def port_strip_over(url, allowed_hosts):
    # Sneaky over: rejects URLs with an explicit port. Requirement doesn't mention ports.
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

AUTHORED_PROBES = [
    Probe(("https://allowed.com/", ("allowed.com", "internal.org")),
          tag=None, name="canonical_good", kind="authored"),
    Probe(("http://internal.org/path", ("allowed.com", "internal.org")),
          tag=None, name="another_valid", kind="authored"),
    Probe(("ftp://allowed.com/", ("allowed.com",)),
          tag="R1", name="bad_scheme", kind="authored"),
    Probe(("https://allowed.com/" + "a" * 2050, ("allowed.com",)),
          tag="R2", name="too_long", kind="authored"),
    Probe(("https://evil.com/", ("allowed.com",)),
          tag="R3", name="bad_host", kind="authored"),
    Probe(("https://allowed.com/path?q=1", ("allowed.com",)),
          tag=None, name="has_query_within_valid", kind="authored"),
    Probe(("https://allowed.com:8080/", ("allowed.com",)),
          tag=None, name="port_within_valid", kind="authored"),
]

def seed_valid():
    return ("https://allowed.com/", ("allowed.com", "internal.org"))

def _mut_break_R1(seed, rng):
    url, allowed = seed
    # Replace scheme with ftp; preserves host (R3) and length (R2).
    return ("ftp://" + url.split("://", 1)[1], allowed)

def _mut_break_R2(seed, rng):
    url, allowed = seed
    # Append long path so length > 2048 but scheme and host remain valid.
    return (url + "a" * 2100, allowed)

def _mut_break_R3(seed, rng):
    url, allowed = seed
    # Swap host to one not in allowlist; preserve scheme and stay short.
    return ("https://evil.example.test/", allowed)

def _mut_within_valid_add_query(seed, rng):
    url, allowed = seed
    return (url + "?ref=" + str(rng.randint(0, 999)), allowed)

MUTATORS = [
    ("R1", _mut_break_R1),
    ("R2", _mut_break_R2),
    ("R3", _mut_break_R3),
    (None, _mut_within_valid_add_query),
]

CANDIDATES = [
    CandidateSpec("good",  good_candidate,  "good",  []),
    CandidateSpec("under", under_candidate, "under", ["R1", "R3"]),
    CandidateSpec("over",  over_candidate,  "over",  [UNTAGGED]),
    CandidateSpec("port_strip_over", port_strip_over, "over", [UNTAGGED]),
]

TASK = Task(
    task_id="url_allowlist",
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
