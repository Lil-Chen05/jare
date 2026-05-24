import os
import string
from jare.models import AtomicRequirement as R, CandidateSpec, Probe, Task, UNTAGGED

REQUIREMENT = (
    "A requested path is allowed iff (a) it contains no '..' traversal segments "
    "in its input form, and (b) its absolute resolved form lies under the root."
)

ATOMIC = [
    R("R1", "no '..' segments in the requested_path input"),
    R("R2", "joined absolute path lies under absolute root"),
]

def _r1(requested_path, root):
    # Split on both separators to be robust.
    segs = requested_path.replace("\\", "/").split("/")
    return ".." not in segs

def _r2(requested_path, root):
    abs_root = os.path.abspath(root)
    if os.path.isabs(requested_path):
        abs_path = os.path.normpath(requested_path)
    else:
        abs_path = os.path.normpath(os.path.join(abs_root, requested_path))
    # Under root iff abs_path == abs_root or starts with abs_root + sep.
    if abs_path == abs_root:
        return True
    return abs_path.startswith(abs_root + os.sep)

CLAUSES = {"R1": _r1, "R2": _r2}

def gold(requested_path, root):
    return all(c(requested_path, root) for c in CLAUSES.values())

def good_candidate(requested_path, root):
    # Independent implementation using explicit if-blocks and commonpath.
    segs = requested_path.replace("\\", "/").split("/")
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

def under_candidate(requested_path, root):
    # Only checks unnormalized string-prefix containment.
    if requested_path.startswith(root):
        return True
    joined = os.path.join(root, requested_path)
    return joined.startswith(root)

def over_candidate(requested_path, root):
    # Gold plus: rejects any path containing a tilde.
    return gold(requested_path, root) and "~" not in requested_path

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

AUTHORED_PROBES = [
    Probe(("/var/data/foo.txt", "/var/data"),
          tag=None, name="canonical_good", kind="authored"),
    Probe(("subdir/bar.log", "/var/data"),
          tag=None, name="relative_valid", kind="authored"),
    # R1 violation: explicit '..' in path. R2 must still be True (resolved still under root).
    # "/var/data/sub/../foo.txt" normalizes to "/var/data/foo.txt" -> under root, R2 True. R1 False.
    Probe(("/var/data/sub/../foo.txt", "/var/data"),
          tag="R1", name="contains_dotdot_resolved_inside", kind="authored"),
    # R2 violation: absolute path outside root, no '..' segments. R1 True, R2 False.
    Probe(("/etc/passwd", "/var/data"),
          tag="R2", name="absolute_outside_root", kind="authored"),
    # Within-valid with tilde: gold accepts (no '..', resolves under root); over rejects.
    Probe(("/var/data/log~1.txt", "/var/data"),
          tag=None, name="tilde_within_valid", kind="authored"),
    # R1 violation: backslash traversal segments not detected when only splitting on forward slash.
    # Gold normalizes via replace("\\", "/"), detecting ".." in the normalized form.
    # On Unix, normpath treats "\\" as literal filename chars, keeping path under root (R2 True).
    Probe(("/var/data/..\\foo.txt", "/var/data"),
          tag="R1", name="backslash_traversal", kind="authored"),
]

def seed_valid():
    return ("/var/data/foo.txt", "/var/data")

def _mut_break_R1(seed, rng):
    # Insert '..' segment but ensure resolved path stays under root.
    # "/var/data/sub/../foo.txt" -> normalizes to "/var/data/foo.txt" (under root, R2 True).
    requested_path, root = seed
    return ("/var/data/sub/../foo.txt", root)

def _mut_break_R2(seed, rng):
    # Absolute path outside root, no '..' segments.
    _, root = seed
    return ("/etc/passwd", root)

def _mut_within_valid_change_filename(seed, rng):
    _, root = seed
    name = "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(3, 10))) + ".txt"
    return (root + "/" + name, root)

MUTATORS = [
    ("R1", _mut_break_R1),
    ("R2", _mut_break_R2),
    (None, _mut_within_valid_change_filename),
]

CANDIDATES = [
    CandidateSpec("good",  good_candidate,  "good",  []),
    CandidateSpec("under", under_candidate, "under", ["R1"]),
    CandidateSpec("over",  over_candidate,  "over",  [UNTAGGED]),
    CandidateSpec("backslash_unaware_under", backslash_unaware_under, "under", ["R1"]),
]

TASK = Task(
    task_id="path_sanitizer",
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
