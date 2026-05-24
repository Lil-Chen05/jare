# Spec Audit Report — passwords / under

## Verdict
**UNDERCONSTRAINED**

- Violated (under): R2, R3, R5, R6

## Original requirement
> A valid password must be at least 12 characters, include uppercase, lowercase, a number, a special character, and must not contain the username.

## Atomic requirements
| ID | Text | Tagged | Agree | Under | Over | Status |
|----|------|-------:|------:|------:|-----:|--------|
| R1 | length >= 12 | 37 | 37 | 0 | 0 | covered |
| R2 | contains uppercase | 27 | 0 | 27 | 0 | under |
| R3 | contains lowercase | 28 | 0 | 28 | 0 | under |
| R4 | contains digit | 23 | 23 | 0 | 0 | covered |
| R5 | contains special character | 28 | 0 | 28 | 0 | under |
| R6 | does not contain username | 28 | 0 | 28 | 0 | under |

## Counterexamples
### R2
- Input: `'abcdefg123!@', 'nino'` (authored, name=no_uppercase)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'abcdefgh12!@', 'nino'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'abcdefgh12!@', 'nino'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)

### R3
- Input: `'ABCDEFG123!@', 'nino'` (authored, name=no_lowercase)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'ABCDEFGH12!@', 'nino'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'ABCDEFGH12!@', 'nino'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)

### R5
- Input: `'Abcdefgh1234', 'nino'` (authored, name=no_special)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'Abcdefgh121A', 'nino'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'Abcdefgh121A', 'nino'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)

### R6
- Input: `'Ninonino123!', 'nino'` (authored, name=contains_username)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'Abcdefgh12!@nino', 'nino'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)
- Input: `'Abcdefgh12!@nino', 'nino'` (fuzz)
  - Candidate verdict: ACCEPT
  - Intended verdict: REJECT (under-constraint)

## Unauditable requirements — needs human judgment
_None — every atomic requirement is testable._

## Probe summary
- Total probes: 210
- Authored: 10, Fuzz: 200
- Agreement rate: 47.1%
- Runtime errors: 0

## Suggested repair
_Repair suggestion skipped (offline mode)._

## Provenance
- Engine version: dev
- Seed: 0
- LLM used for repair: none
- LLM used for labels: **none — labels come from the gold predicate.**
