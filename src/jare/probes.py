import random
from .models import AtomicRequirement, Probe, Task

def validate_tags(reqs: list[AtomicRequirement], probes: list[Probe]) -> None:
    known = {r.id for r in reqs}
    for p in probes:
        if p.tag is not None and p.tag not in known:
            raise ValueError(f"Probe tag {p.tag!r} (name={p.name!r}) "
                             f"does not match any atomic requirement: {sorted(known)}")

def build_probes(task: Task) -> list[Probe]:
    validate_tags(task.atomic_requirements, task.authored_probes)
    rng = random.Random(task.seed)
    out: list[Probe] = list(task.authored_probes)
    if not task.mutators:
        return out
    for _ in range(task.fuzz_n):
        tag, mut = task.mutators[rng.randrange(len(task.mutators))]
        seed = task.seed_valid()
        inputs = mut(seed, rng)
        out.append(Probe(inputs=tuple(inputs), tag=tag, name=None, kind="fuzz"))
    return out
