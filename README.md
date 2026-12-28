# cooldown-proof

[![CI](https://github.com/openbenchwork/cooldown-proof/actions/workflows/ci.yml/badge.svg)](https://github.com/openbenchwork/cooldown-proof/actions/workflows/ci.yml)

A deterministic conformance harness for **release-age cooldowns** (also called dependency cooldowns or minimum release age) in six package managers: **npm, pnpm, Yarn, Bun, uv, and pip**.

It serves synthetic npm/PyPI registries on loopback with controlled publish timestamps, then runs real package-manager clients in disposable Docker containers. There is no paid API, model weight, GPU, or outside registry access during an install under test. Every case is isolated, stored transactionally in SQLite, resumable after interruption, and safe to run while other low-priority work shares the machine.

## Current snapshot — 2026-12-27

| Manager | Version tested | Cases | Matched | Violations |
|---|---:|---:|---:|---:|
| npm | 12.2.3 | 25 | 23 | 2 |
| pnpm | 12.31.0 | 25 | 25 | 0 |
| Yarn | 4.19.0 | 25 | 25 | 0 |
| Bun | 1.5.0 | 25 | 24 | 1 |
| uv | 0.14.0 | 25 | 25 | 0 |
| pip | 26.3.1 | 25 | 25 | 0 |
| **Total** | | **150** | **147** | **3** |

`Matched` means the observed behavior equals the expected behavior. 147 matched breaks down into **112 conformant**, **28 documented behaviors/exemptions**, and **7 documented gaps** (mostly lockfile pins that skip resolution-time checks). The **3 violations** represent **2 distinct current behaviors**:

1. **npm 12.2.3 missing-time fail-open** (`npm-09`, `npm-10`): with `min-release-age=1`, npm exits 0 and installs a 1-hour-old `demo@1.2.0` when the registry omits `time` entirely or omits only the newest version's timestamp. The npm docs do not document a missing-time exemption; the harness expected fail-closed behavior.
2. **Bun 1.5.0 `bunx` ignores project `bunfig.toml`** (`bun-16`): with project `minimumReleaseAge = 86400`, `bunx demo@latest` runs `1.2.0` (1 hour old) instead of `1.1.0` (2 days old). The CLI flag works (`bun-25`), and `bun install` honors project config (`bun-02`).

Two historical known-bug regressions are also reproduced in a separate profile:

- **oven-sh/bun#30748** — Bun 1.3.14 `bunx --minimum-release-age=3155760000` silently runs the recent package (`1.1.0`).
- **pnpm/pnpm#10008** — pnpm 10.17.0 ignores workspace `minimumReleaseAge` when a workspace package's `.npmrc` has `shared-workspace-lockfile = false`; current pnpm 12.31.0 is fixed.

Every finding, including per-case expected/actual evidence, is in [reports/findings.md](reports/findings.md), [reports/matrix.md](reports/matrix.md), [reports/matrix.json](reports/matrix.json), and [reports/matrix.csv](reports/matrix.csv). Historical bug runs are in [reports/known-bugs.md](reports/known-bugs.md).

No upstream issue or PR is filed automatically. Findings are written for human review; maintainer confirmation is not claimed.

## Gate

The project is retroactively gated under the workspace gate protocol: only local, measurable success and kill criteria are used, and external maintainer confirmation/adoption is excluded as a post-release concern.

- Pre-registered criteria and kill criteria: [GATE.md](GATE.md)
- Automated check: `python experiments/check_gate.py` recomputes every criterion from the checked-in `reports/matrix.json` and `reports/known-bugs.json` rows, hashes the evidence artifacts, and writes [reports/gate.json](reports/gate.json). It exits non-zero on failure and fails closed on missing or corrupt evidence.
- Freshness check: `python experiments/check_gate.py --check` runs in CI.
- Current result: **pass** — 150 cases (25 per manager), 2 distinct undocumented violation behaviors across 3 cases/2 managers, and 2 historical known-bug reproductions; see `reports/gate.json` for the recomputed values and hashes.

## What is tested

Each manager has **25 deterministic cases** covering:

- cooldown disabled, enabled at 1 day, enabled at 7 days, and manager defaults
- exact mature vs. exact too-new versions
- boundary timestamps (23 h blocked, 25 h allowed)
- direct and transitive dependencies
- missing and invalid publish timestamps
- project config, environment variable, CLI flag, and precedence
- package-name, glob, and version exclusions where supported
- lockfile and frozen/immutable install paths
- exec paths: `npx`, `pnpm dlx`, `yarn dlx`, `bunx`, and `uvx`
- manager-specific paths: `npm ci`, Yarn `add --no-time-gate`, pnpm workspace lockfiles, `uv sync` / `uv lock`, pip requirements/download/wheel/direct URL

The full list is available with `cooldown-proof list` (or `list --json`).

### Defaults matter

- **pnpm 12** defaults `minimumReleaseAge` to **1440 minutes** (1 day) and re-checks existing lockfile entries.
- **Yarn 4.19** defaults `npmMinimalAgeGate` to **1 day**.
- **npm, Bun, uv, and pip** have the gate off by default.
- Generic lockfile pins **do** bypass resolution-time gates in npm, Yarn, Bun, and `uv sync --frozen`; their own docs/issues or public analyses describe that behavior. pnpm rejects violating lockfile entries; pip rejects pinned requirements; `uv sync` without `--frozen` re-resolves.

## Quick start

Requirements: Python 3.11+, [uv](https://docs.astral.sh/uv/), Docker, and network access only for the initial image builds/pulls.

```bash
uv sync --extra dev

docker build -t cooldown-proof-node:dev -f docker/node.Dockerfile .
docker build -t cooldown-proof-python:dev -f docker/python.Dockerfile .
docker build -t cooldown-proof-node-pnpm10:dev -f docker/node-pnpm10.Dockerfile .
docker pull oven/bun:1.5.0
docker pull oven/bun:1.3.14

uv run cooldown-proof list
uv run cooldown-proof run --db artifacts/cooldown-proof.sqlite \
  --json-out reports/matrix.json \
  --csv-out reports/matrix.csv \
  --md-out reports/matrix.md

# Historical known-bug regression profile
uv run cooldown-proof run --db artifacts/known-bugs.sqlite \
  --include-known-bugs \
  --case known-bun-1.3.14-bunx-flag \
  --case known-pnpm-10.17.0-workspace \
  --json-out reports/known-bugs.json \
  --csv-out reports/known-bugs.csv \
  --md-out reports/known-bugs.md
```

Interrupted runs resume without redoing completed cases:

```bash
uv run cooldown-proof run --db artifacts/cooldown-proof.sqlite --resume
```

Other commands:

```bash
uv run cooldown-proof report --db artifacts/cooldown-proof.sqlite \
  --json-out reports/matrix.json --csv-out reports/matrix.csv --md-out reports/matrix.md
uv run pytest -q -m "not docker"   # unit tests only
uv run pytest -q                  # unit + Docker smoke/known-bug tests
python experiments/check_gate.py  # recompute gate and write reports/gate.json
python experiments/check_gate.py --check  # CI freshness check
```

## Case matrix

Cases are pure data in [`src/cooldown_proof/scenarios.py`](src/cooldown_proof/scenarios.py). Every case specifies its manager, fixture, project setup, runner, assertion, documentation link, and expected classification. `Case` IDs are stable (`<manager>-NN-...`).

- `fixture`: synthetic package graph and timestamps (`demo`, `demo_simple`, `boundary`, `root_child`, `root_recent_child`, `root_only_recent`, `scoped`, `utils`, `undated`, `partial`, `invalid_time`, `demo_other`)
- `setup`: manager-specific project/env/CLI configuration (and optional lockfile prime phase)
- `runner`: package-manager invocation (`install`, `ci`, `dlx`, `add`, `uv sync`, `pip download`, etc.)
- `expected`: success/failure, installed versions, stdout, wheels, or forbidden recent versions
- `classification`: `conformant`, `documented_behavior`, `documented_gap`, or `known_bug` for historical regressions

The harness evaluates each run using installed-artifact inspection, not only the exit code. A failed install still fails the case if a forbidden recent package is present in `node_modules`, site-packages, or a wheel directory.

## Safety and isolation

- Synthetic registries bind only to `127.0.0.1`; Docker uses `--network host` only so clients inside containers can reach that loopback server. No outside registry is called by the fixtures.
- Package-manager clients run in disposable containers with `--cpus 2`, `--memory 2g`, and a bounded `512m` tmpfs `/tmp` (with `exec` enabled so package binaries can run there).
- Runs are sequential: one container at a time.
- uv is run inside the pinned Python image, not against the host's uv installation.
- SQLite uses WAL + `synchronous=FULL` and commits each case individually. An interrupted run can be resumed.
- No secrets, paid APIs, model weights, or GPU use. No automatic upstream issue/PR filing.

## Prior art and honesty

The closest prior art found during project selection was:

- [cooldowns.dev](https://cooldowns.dev/) — a guide and support matrix for dependency cooldowns across package managers
- [release-age-gating](https://github.com/Inbell1s/release-age-gating) — a functional test against the live registry
- [Konishi's comparison](https://hidekazu-konishi.com/entry/dependency_cooldowns_by_package_manager.html) — a comparison article that notes behavior was not directly tested
- [oven-sh/bun#30748](https://github.com/oven-sh/bun/issues/30748) and [pnpm/pnpm#10008](https://github.com/pnpm/pnpm/issues/10008) — known-bug reports

The gap this repository fills is a **deterministic, synthetic-registry conformance matrix** across npm, pnpm, Yarn, Bun, uv, and pip, including transitive dependencies, existing lockfiles, exec paths, configuration precedence, exclusions, and missing/tampered timestamps. It is not a complete implementation of any registry or package manager; it is an executable compatibility and policy test.

The matrix is a snapshot tied to the pinned versions on 2026-12-27. The two historical issues were reproduced from their documented versions, and the current violations are measured against our stated security expectations and the linked docs. External maintainers have not been asked to confirm them. Prior-art and novelty claims should be rechecked before any publication.

## Repository layout

```text
src/cooldown_proof/
  registry.py         synthetic npm registry server
  pypi_registry.py    synthetic PEP 691/700 PyPI simple index server
  scenarios.py        150 cases, fixtures, expected behavior, docs links
  runners.py          Docker runners and resource caps
  harness.py          execution, artifact inspection, evaluation, SQLite store
  reporting.py        JSON/CSV/Markdown export and summaries
  cli.py              `cooldown-proof` CLI
  __main__.py         `python -m cooldown_proof`
docker/
  node.Dockerfile     Node 24 + npm 12.2.3 + pnpm 12.31.0 + Yarn 4.19.0
  python.Dockerfile   Python 3.12 + pip 26.3.1 + uv 0.14.0
  node-pnpm10.Dockerfile  historical pnpm 10.17.0 image for bug repro
experiments/
  check_gate.py       recomputes local gate criteria/kills and writes reports/gate.json
tests/
  test_registry.py, test_npm_runner.py, test_scenarios.py,
  test_harness_unit.py, test_docker_matrix.py, test_gate.py
GATE.md               pre-registered local success/kill criteria
reports/              checked-in matrix, findings, known-bugs, and gate artifacts
docs/methodology.md    case design, oracle, and classification rules
```

## License

Apache-2.0. See [LICENSE](LICENSE).
