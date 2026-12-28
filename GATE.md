# cooldown-proof gate

This project is retroactively gated under the workspace gate protocol
(`GATE_PROTOCOL.md`, "Note on earlier batches"). The gate uses only local,
measurable criteria recomputed from checked-in evidence rows. External
maintainer confirmation, upstream issue/PR acceptance, and adoption are
excluded as post-release/distribution concerns.

## Evidence

- `reports/matrix.json` — 150-case current-release matrix (25 cases for each of
  npm, pnpm, Yarn, Bun, uv, and pip); violation rows have
  `status == "violation"` and `classification == "violation"`.
- `reports/known-bugs.json` — separate historical known-bug reproduction
  profile; reproduced rows have `status == "known_bug"`,
  `classification == "known_bug"`, `historical == true`, and a distinct issue
  URL.
- SHA-256 hashes for `reports/matrix.json`, `reports/known-bugs.json`,
  `reports/matrix.csv`, and `reports/known-bugs.csv` are recorded in
  `reports/gate.json`.

## Pre-registered success criteria

| ID | Criterion | Threshold | Fail-closed rule |
|---|---|---:|---|
| `standard_cases` | Completed standard-matrix rows, zero harness errors | >= 150 | Missing/unparseable matrix, incomplete run, or any error row fails |
| `manager_coverage` | Minimum cases per required manager (npm, pnpm, yarn, bun, uv, pip) | >= 25 | Any required manager missing or below 25 fails |
| `undocumented_violation_behaviors` | Distinct undocumented current violation behaviors computed from `violation` rows grouped by manager + dimension; must span >= 2 managers and >= 2 cases | >= 2 | Fewer than 2 distinct behaviors, fewer than 2 managers, or fewer than 2 rows fails |
| `historical_known_bugs_reproduced` | Distinct historical known-bug reproductions in the separate profile | >= 2 | Fewer than 2 distinct issue reproductions fails |

The original proposal's external-maintainer-confirmation clause is removed for
this retroactive gate per `GATE_PROTOCOL.md`.

## Kill criteria

| ID | Kill condition | Local detection |
|---|---|---|
| `evidence_integrity` | Evidence is missing/unparseable, a run is not completed, a row has a harness error or malformed state, or recorded summaries disagree with the rows | Any integrity issue triggers the kill |
| `matrix_case_shortfall` | Fewer than 150 standard cases or fewer than 25 cases for any required manager | Recomputed row totals |
| `violation_shortfall` | Fewer than 2 distinct undocumented violation behaviors across >= 2 managers/cases | Recomputed violation rows |
| `known_bug_shortfall` | Fewer than 2 distinct historical known-bug reproductions | Recomputed known-bug rows |

## Automated check

`experiments/check_gate.py` recomputes every criterion and kill from the rows in
`reports/matrix.json` and `reports/known-bugs.json` (nothing is hardcoded as an
expected outcome), hashes the checked-in evidence artifacts, writes
`reports/gate.json`, and exits non-zero when the gate fails. Missing or
corrupt evidence produces `gate_passed: false` and triggered kills rather than
crashing open.

```bash
python experiments/check_gate.py          # recompute and write reports/gate.json
python experiments/check_gate.py --check  # verify checked-in reports/gate.json is fresh and passing
```

Decision rule: `gate_passed == true` and no kill triggered -> counted/released.
Otherwise the project is not counted and must be fixed before release.
CI runs the freshness check and the gate tests on every push/tag.
