import random
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

Mutator = Callable[[tuple, random.Random], tuple]

UNTAGGED = "__untagged__"

DIAGNOSIS_TEXT: dict[str, str] = {
    "GOOD": "GOOD",
    "UNDER": "UNDERCONSTRAINED",
    "OVER": "OVERCONSTRAINED",
    "MIXED": "MIXED (under and over)",
}

ProbeKind = Literal["authored", "fuzz"]
Diagnosis = Literal["GOOD", "UNDER", "OVER", "MIXED"]
ExpectedDiagnosis = Literal["good", "under", "over", "mixed"]
CoverageStatus = Literal["covered", "under", "over", "mixed", "unauditable"]

@dataclass(frozen=True)
class AtomicRequirement:
    id: str
    text: str
    testable: bool = True

@dataclass(frozen=True)
class Probe:
    inputs: tuple[Any, ...]
    tag: str | None = None
    name: str | None = None
    kind: ProbeKind = "authored"

@dataclass(frozen=True)
class LabeledProbe:
    inputs: tuple[Any, ...]
    intended_label: bool
    name: str | None = None
    rationale: str | None = None

@dataclass
class CandidateSpec:
    name: str
    predicate: Callable[..., bool]
    expected_diagnosis: ExpectedDiagnosis
    expected_violated: list[str] = field(default_factory=list)

@dataclass
class Task:
    task_id: str
    requirement: str
    atomic_requirements: list[AtomicRequirement]
    clauses: dict[str, Callable[..., bool]]
    gold: Callable[..., bool]
    candidates: list[CandidateSpec]
    authored_probes: list[Probe]
    seed_valid: Callable[[], tuple[Any, ...]]
    mutators: list[tuple[str | None, Mutator]]
    fuzz_n: int = 200
    seed: int = 0

@dataclass
class ProbeResult:
    probe: Probe
    gold_label: bool | None
    candidate_label: bool | None
    outcome: Literal["agree", "under", "over", "error"]

@dataclass
class RequirementCoverage:
    req_id: str
    text: str
    n_tagged: int
    n_agree: int
    n_under: int
    n_over: int
    status: CoverageStatus

@dataclass
class SpecAudit:
    task_id: str
    candidate_name: str
    diagnosis: Diagnosis
    violated_under: list[str]
    violated_over: list[str]
    coverage: list[RequirementCoverage]
    counterexamples: dict[str, list[ProbeResult]]
    n_probes: int
    n_authored: int
    n_fuzz: int
    agreement_rate: float
    runtime_errors: int
    unauditable: list[AtomicRequirement]
    repair_text: str | None
