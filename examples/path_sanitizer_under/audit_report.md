# Spec Audit Report — path_sanitizer / under

## Verdict
**UNDERCONSTRAINED**

- Violated (under): R1

## Original requirement
> A requested path is allowed iff (a) it contains no '..' traversal segments in its input form, and (b) its absolute resolved form lies under the root.

## Atomic requirements
| ID | Text | Tagged | Agree | Under | Over | Status |
|----|------|-------:|------:|------:|-----:|--------|
| R1 | no '..' segments in the requested_path input | 62 | 0 | 62 | 0 | under |
| R2 | joined absolute path lies under absolute root | 70 | 70 | 0 | 0 | covered |

## Counterexamples
### R1
- Input: `'/var/data/sub/../foo.txt', '/var/data'` (authored, name=contains_dotdot_resolved_inside)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'/var/data/sub/../foo.txt', '/var/data'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'/var/data/sub/../foo.txt', '/var/data'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)

## Unauditable requirements — needs human judgment
_None — every atomic requirement is testable._

## Probe summary
- Total probes: 205
- Authored: 5, Fuzz: 200
- Agreement rate: 69.8%
- Runtime errors: 0

## Suggested repair
_Repair suggestion skipped (offline mode)._

## Provenance
- Engine version: dev
- Seed: 0
- LLM used for repair: none
- LLM used for labels: **none — labels come from the gold predicate.**
