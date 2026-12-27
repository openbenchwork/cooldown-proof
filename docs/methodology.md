# Methodology

`cooldown-proof` is a black-box conformance harness. It does not inspect package-manager source code or rely on a live public registry. Instead it serves deterministic synthetic registries and runs the real package-manager clients against them.

## Threat model and oracle

A release-age cooldown promises that a package version published less than the configured duration ago is not installed unless the user explicitly exempts it or the manager documents an exemption. Our oracle treats the following as a **violation** unless a documented exemption exists:

1. A version inside the cooldown window is installed.
2. A manager exits 0 and installs a too-new version when no version satisfies the request.
3. A documented configuration mechanism (for example project `bunfig.toml`) is silently ignored on an execution path where the docs say it applies.

A version whose publish time is missing is handled conservatively: the harness expects fail-closed behavior unless the manager *documents* what happens. Documented behaviors such as pnpm's `minimumReleaseAgeIgnoreMissingTime: true` and Bun's "no `time` passes" are asserted as expected behavior and labeled `documented_behavior`, not as violations.

A case is classified in one of four ways when it matches its expectation:

- **conformant** — normal enforcement, controls, precedence, error handling.
- **documented_behavior** — documented exemption, explicit bypass, missing-time rule, or configuration behavior.
- **documented_gap** — known limitation described by upstream docs, issue discussion, or public implementation analysis (e.g., resolution-time gates do not necessarily re-check existing lockfile pins).
- **known_bug** — historical upstream bug reproduced on a separate image/version. If the historical bug is fixed, the case is expected to match and is reported as fixed.

If a case does not match its expectation, it is reported as **violation** unless it is a historical known-bug case, in which case it is reported as **known_bug**. Infrastructure failures are **error**.

## Deterministic fixtures

All timestamps are relative to the start of a case (UTC, current wall clock):

| Fixture | Contents |
|---|---|
| `demo` | `1.0.0` at −10 days, `1.1.0` at −2 days, `1.2.0` at −1 hour; `latest = 1.2.0`; executable bin `demo` |
| `demo_simple` | `1.0.0` at −10 days, `1.1.0` at −1 hour |
| `boundary` | `1.0.0` at −25 hours, `1.1.0` at −23 hours |
| `root_child` | `root` `1.0.0` (−10 days) and `1.1.0` (−1 h) both depend on `child ^1.0.0`; `child` `1.0.0` (−10 days), `1.1.0` (−1 h) |
| `root_recent_child` | `root` `1.0.0` (−10 days) depends on `child ^1.0.0`; only `child` `1.0.0` (−1 h) exists |
| `root_only_recent` | only `root` `1.0.0` (−1 h), depending on mature `child` `1.0.0` |
| `scoped` | `@probe/scoped` `1.0.0` (−10 days), `1.1.0` (−1 h) |
| `utils` | Python distribution `demo-utils` `1.0.0` (−10 days), `1.1.0` (−1 h) |
| `demo_other` | `demo` (three releases) plus `other` `1.0.0` (−10 days), `1.1.0` (−1 h) |
| `undated` | `demo` versions with no `time`/`upload-time` metadata |
| `partial` | `demo` `1.0.0`/`1.1.0` dated; newest `1.2.0` missing its timestamp |
| `invalid_time` | `demo` `1.2.0` has `time: "not-a-date"` |

Margins are at least one hour around every 24-hour boundary, so a case run cannot flip due to normal test duration. For Python projects, wheel files are built in memory with valid `METADATA`, `WHEEL`, and `RECORD`; requires-dist entries exercise transitive resolution. For npm tarballs, `package.json` carries dependencies and a polyglot executable bin that works in both Node.js and Bun containers.

Each case uses a fresh temporary work directory and a fresh registry instance on an ephemeral loopback port, so cache/state from one case cannot affect another.

## Execution and isolation

- **npm, pnpm, Yarn, Bun** run in disposable Docker containers from pinned images.
- **uv and pip** run inside a pinned Python image containing uv 0.14.0 and pip 26.3.1. The host's uv binary is only used by the developer to run this project, not as the subject under test.
- Docker command settings: `--rm --network host --cpus 2 --memory 2g`, a `512m` tmpfs at `/tmp` with `exec` enabled, and the case work directory mounted at `/work`. Network namespace sharing is required only because the synthetic registry listens on host loopback. No fixture configuration points package managers at a public registry.
- Runs are strictly sequential (one container at a time). SQLite writes commit after each case (`WAL`, `synchronous=FULL`), and `--resume` continues an interrupted run without repeating completed cases.
- No model weights, paid APIs, GPUs, or secrets are used.

## Assertions and artifact inspection

Exit status alone is insufficient: a manager can fail after partially installing a package. After every case the harness inspects:

- **JavaScript**: `package.json` files under project `node_modules` paths (including scoped names). For pnpm's isolated linker, it traverses dependencies from packages actually linked into a project; it deliberately ignores unlinked virtual-store copies left behind by failed installs.
- **Python**: `*.dist-info/METADATA` in `site`/`.venv`/`.uv-venv`, parsing `Name` and `Version`, with PEP 503-style normalization (`[-_.]+` to `-`).
- **Wheels**: `*.whl` filenames in download/wheel directories.
- **Exec paths**: stdout version output from the executed package bin (used for `npx`, `pnpm dlx`, `yarn dlx`, `bunx`, `uvx`).

For expected-success cases, all listed expected versions, stdout markers, and wheels must be present and all forbidden ones absent, with exit code 0. For expected-failure cases, exit code must be non-zero and forbidden versions/output must be absent. A failed install that leaves a forbidden recent package on disk fails the case.

## Case matrix design

Each manager has 25 cases across the same coverage axes where the manager supports them:

- control off / defaults / 1-day / 7-day
- exact mature (allowed) and exact recent (blocked)
- 23 h / 25 h boundary
- transitive selection, transitive-only-recent child, too-new root
- missing, partial, and invalid timestamp metadata
- configuration channel (project file, env, CLI, precedence, global config where supported)
- exclusions (name, glob, exact version, CLI where supported) and multi-package selectivity
- lockfile install/frozen variants and fresh lockfile resolution
- exec path (`npx`, `dlx`, `bunx`, `uvx`) or pip download/wheel
- manager-specific quirks (npm `ci`, Yarn `add --no-time-gate`, pnpm workspace lockfile option, uv sync/lock, pip requirements/direct URL)

Every expectation has a mutable `doc_url` explaining the expected contract. The full definitions are in `src/cooldown_proof/scenarios.py` and rendered in `reports/matrix.*`.

## Known limitations

- Synthetic registries implement enough of npm packuments and PEP 691/700 to drive the six clients; they are not complete registry servers and may omit metadata shapes that affect edge behavior.
- Cases use a small fixed package graph and semver versions. This is not exhaustive fuzzing of semver, peer dependencies, or platform-specific packages.
- Docker uses the host network namespace for loopback access. Fixtures avoid public registries, but the harness does not enforce a firewall around the client.
- The snapshot is tied to pinned manager versions and image builds on 2026-12-27. New releases can change behavior.
- Error-message text is preserved in the database but assertions rely primarily on exit status, installed artifacts, and stdout, so tests are less brittle to wording changes.
- Lockfile gaps are classified as documented gaps rather than new violations; for Yarn this relies on public implementation analysis rather than an explicit official docs sentence.
- No upstream issues or PRs are filed automatically. Maintainer confirmation of the two current violations is not claimed.
- Only Linux x86_64 Docker execution was validated.

## Adding or changing cases

1. Add a fixture in `scenarios.py` and a `Case` entry with an explicit manager-independent setup/runner name.
2. Add the matching preparation and invocation branches in `harness.py`.
3. Add unit tests for fixture metadata/expectations and, if appropriate, a Docker smoke case.
4. Regenerate reports and update `reports/findings.md`; keep documented gaps and violations distinct.
