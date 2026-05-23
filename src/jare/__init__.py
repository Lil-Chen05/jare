from importlib import import_module
from .models import (AtomicRequirement, LabeledProbe, Probe, CandidateSpec, Task,
                     ProbeResult, RequirementCoverage, SpecAudit)
from .differential import score_all
from .probes import build_probes
from .auditor import classify
from . import llm_client

def audit(task: Task, candidate_name: str) -> SpecAudit:
    cs = next((c for c in task.candidates if c.name == candidate_name), None)
    if cs is None:
        raise ValueError(
            f"Unknown candidate {candidate_name!r} for task {task.task_id!r}; "
            f"available: {[c.name for c in task.candidates]}"
        )
    probes = build_probes(task)
    results = score_all(cs.predicate, task.gold, probes)
    return classify(task.task_id, candidate_name, task.atomic_requirements, results)

def load_task(module_path: str) -> Task:
    """e.g. 'tasks.passwords' -> the module's TASK object."""
    return import_module(module_path).TASK

__all__ = ["audit", "load_task", "AtomicRequirement", "LabeledProbe", "Probe", "CandidateSpec",
           "Task", "ProbeResult", "RequirementCoverage", "SpecAudit",
           "llm_client"]
