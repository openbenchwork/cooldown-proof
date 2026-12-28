# Changelog

## [0.1.0] - 2026-12-28

Initial public release candidate; evidence snapshot dated 2026-12-27.

### Added

- Deterministic loopback synthetic registries:
  - npm-compatible packument/tarball registry with controlled `time` metadata
  - PEP 691/700 JSON PyPI simple index with controlled `upload-time` metadata
  - fixture support for missing/partial/invalid timestamps, scoped packages, transitive dependencies, and executable package bins
- Six package-manager runners pinned to current releases at release time:
  - npm 12.2.3, pnpm 12.31.0, Yarn 4.19.0 (Node 24 image)
  - Bun 1.5.0
  - uv 0.14.0, pip 26.3.1 (Python 3.12 image)
- 150 deterministic conformance cases (25 per manager) covering controls, defaults, exact versions, boundary timestamps, transitive dependencies, exclusions, config precedence, missing/invalid metadata, lockfiles, workspace options, and exec/download paths.
- Separate historical known-bug profile with Bun 1.3.14 and pnpm 10.17.0 images.
- SQLite result store with per-case commits, WAL, and `--resume` support.
- CLI: `list`, `run`, `report`; JSON/CSV/Markdown export.
- Checked-in artifacts: `reports/matrix.{json,csv,md}`, `reports/known-bugs.{json,csv,md}`, `reports/findings.md`.
- Unit tests (non-Docker), Docker smoke tests, historical known-bug tests, CLI/report tests, and GitHub Actions CI.
- Resource-bounded Docker execution (2 CPUs, 2 GB RAM, 512 MB tmpfs, sequential) and loopback-only fixtures.

### Findings recorded

- 147/150 standard cases matched expected behavior; 3 cases reported as violations across 2 distinct current behaviors:
  - npm 12.2.3 installs a 1-hour-old release under a 1-day `min-release-age` when `time` metadata is missing entirely or for the newest version.
  - Bun 1.5.0 `bunx` ignores project-local `bunfig.toml` `minimumReleaseAge` (CLI flag and `bun install` work).
- Two historical known-bug reproductions passed as expected:
  - oven-sh/bun#30748 on Bun 1.3.14 (`bunx` ignored `--minimum-release-age`).
  - pnpm/pnpm#10008 on pnpm 10.17.0 (workspace `shared-workspace-lockfile=false` ignored `minimumReleaseAge`).
- Documented gaps recorded for lockfile pins in npm, Yarn, Bun, and `uv sync --frozen`; pnpm rejects violating lockfile pins.

### Retroactive gate (2026-12-28)

- Added `GATE.md` pre-registering local success/kill criteria; external maintainer confirmation and adoption are excluded per the retroactive gate protocol.
- Added `experiments/check_gate.py`, which recomputes criteria/kills from the checked-in `reports/matrix.json` and `reports/known-bugs.json` rows, records SHA-256 evidence hashes, writes `reports/gate.json`, supports `--check` freshness validation, and fails closed on missing/corrupt evidence.
- Added `tests/test_gate.py` covering gate pass, threshold recomputation, fail-closed evidence handling, and CLI freshness; CI now runs the gate freshness check and tests.
- Gate result: passed — 150 cases (25 per manager), 2 distinct undocumented violation behaviors across 3 cases/2 managers, 2 historical known-bug reproductions.

### Notes

- No upstream issues or PRs were filed automatically; findings are for human review.
- Results are pinned to the versions and image digests built on 2026-12-27.
