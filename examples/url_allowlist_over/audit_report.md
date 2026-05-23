# Spec Audit Report — url_allowlist / over

## Verdict
**OVERCONSTRAINED**

- Violated (over): __untagged__

## Original requirement
> A URL is allowed iff its scheme is 'http' or 'https', the URL parses to a non-empty host of reasonable length, and its host (lowercased, port stripped) is in the allowed-hosts list.

## Atomic requirements
| ID | Text | Tagged | Agree | Under | Over | Status |
|----|------|-------:|------:|------:|-----:|--------|
| R1 | scheme in {http, https} | 58 | 58 | 0 | 0 | covered |
| R2 | url parses with non-empty host and total length <= 2048 | 50 | 50 | 0 | 0 | covered |
| R3 | host (lowercased, port stripped) in allowed_hosts | 47 | 47 | 0 | 0 | covered |

## Counterexamples
### untagged
- Input: `'https://allowed.com/path?q=1', ('allowed.com',)` (authored, name=has_query_within_valid)
  - Candidate verdict: REJECT
  - Intended verdict: ACCEPT (over-constraint)
- Input: `'https://allowed.com/?ref=776', ('allowed.com', 'internal.org')` (fuzz)
  - Candidate verdict: REJECT
  - Intended verdict: ACCEPT (over-constraint)
- Input: `'https://allowed.com/?ref=41', ('allowed.com', 'internal.org')` (fuzz)
  - Candidate verdict: REJECT
  - Intended verdict: ACCEPT (over-constraint)

## Unauditable requirements — needs human judgment
_None — every atomic requirement is testable._

## Probe summary
- Total probes: 206
- Authored: 6, Fuzz: 200
- Agreement rate: 76.2%
- Runtime errors: 0

## Suggested repair
_Repair suggestion skipped (offline mode)._

## Provenance
- Engine version: dev
- Seed: 0
- LLM used for repair: none
- LLM used for labels: **none — labels come from the gold predicate.**
