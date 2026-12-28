# AGENTS.md — cooldown-proof

## Project

Conformance harness for **release-age cooldowns** in package managers. It uses a local
synthetic registry with controlled publish timestamps so tests are deterministic, offline
for the install under test, CPU-only, and safe to run beside OAMD.

Public repo: `openbenchwork/cooldown-proof` (Apache-2.0).

## Rules

- Work only in this repo; do not touch other projects or workspace-level docs.
- No paid APIs, model weights, or GPU. Package managers run in disposable Docker
  containers where possible; uv/pip also run inside the pinned Python image.
- Every test case records the manager/version, config, timestamp, expected behavior, and
  actual installed version or error; one result per case, transactional/resumable.
- Distinguish **documented behavior**, **known bug**, **documented gap**, and
  **unexpected violation**. Do not claim a violation without checking the manager's docs
  and reproducing it.
- No automatic upstream issue/PR filing. Reports go in `reports/` for human review.
- Gate: `GATE.md` pre-registers local success/kill criteria (external maintainer
  confirmation/adoption excluded). `experiments/check_gate.py` recomputes all values from
  checked-in `reports/matrix.json` and `reports/known-bugs.json` rows, writes
  `reports/gate.json`, and fails closed; never hardcode gate outcomes. Keep `gate.json`
  fresh (`--check` runs in CI).
- Keep tests low-priority: one container at a time, 2 CPU cores, 2 GB memory, bounded
  tmpfs; never exceed OAMD's headroom.
- No secrets. Local registries bind only to loopback; Docker uses `--network host` only
  for tests against the loopback registry.

## Pinned versions (snapshot 2026-12-27)

- Node 24 + npm 12.2.3, pnpm 12.31.0, Yarn 4.19.0 (`cooldown-proof-node:dev`)
- Bun 1.5.0; historical repro image Bun 1.3.14
- Python 3.12 + pip 26.3.1 + uv 0.14.0 (`cooldown-proof-python:dev`)
- Historical pnpm 10.17.0 (`cooldown-proof-node-pnpm10:dev`)

## Commands

```bash
uv sync --extra dev
uv run ruff check .
uv run pytest -q -m "not docker"
uv run pytest -q
python experiments/check_gate.py
python experiments/check_gate.py --check

docker build -t cooldown-proof-node:dev -f docker/node.Dockerfile .
docker build -t cooldown-proof-python:dev -f docker/python.Dockerfile .
docker build -t cooldown-proof-node-pnpm10:dev -f docker/node-pnpm10.Dockerfile .
docker pull oven/bun:1.5.0
docker pull oven/bun:1.3.14

uv run cooldown-proof list
uv run cooldown-proof run --db artifacts/cooldown-proof.sqlite \
  --json-out reports/matrix.json --csv-out reports/matrix.csv --md-out reports/matrix.md
uv run cooldown-proof run --db artifacts/known-bugs.sqlite --include-known-bugs \
  --case known-bun-1.3.14-bunx-flag --case known-pnpm-10.17.0-workspace \
  --json-out reports/known-bugs.json --csv-out reports/known-bugs.csv --md-out reports/known-bugs.md
```

## Layout

- `src/cooldown_proof/registry.py` — synthetic npm registry server
- `src/cooldown_proof/pypi_registry.py` — synthetic PEP 691/700 PyPI simple index
- `src/cooldown_proof/scenarios.py` — deterministic package/time fixtures and 150 cases
- `src/cooldown_proof/runners.py` — Docker runners, pinned images, resource caps
- `src/cooldown_proof/harness.py` — execution, artifact inspection, evaluation, SQLite store
- `src/cooldown_proof/reporting.py` — JSON/CSV/Markdown reports
- `src/cooldown_proof/cli.py` — harness CLI (`list`, `run`, `report`)
- `docker/` — pinned images and historical pnpm 10 repro image
- `GATE.md` — pre-registered local success/kill criteria
- `experiments/check_gate.py` — gate recomputation/freshness script
- `tests/test_gate.py` — gate pass/fail/fail-closed/freshness tests
- `reports/` — checked-in matrix, known-bug, findings, and gate artifacts
- `docs/methodology.md` — oracle, fixtures, isolation, and limitations
