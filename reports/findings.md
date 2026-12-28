# cooldown-proof findings — v0.1.0

Snapshot date: **2026-12-27**  
Run: 150 standard cases + 2 historical known-bug reproductions  
Environment: HP EliteDesk 8 Mini G1i, Ubuntu 26.04, CPU-only, Docker containers capped at 2 CPUs / 2 GB RAM / 512 MB tmpfs, one container at a time.  
No paid APIs, model weights, GPUs, or real registry traffic during installs under test.

| Manager | Version | Cases | Matched | Conformant | Documented behavior | Documented gap | Violation |
|---|---:|---:|---:|---:|---:|---:|---:|
| npm | 12.2.3 | 25 | 23 | 17 | 4 | 2 | 2 |
| pnpm | 12.31.0 | 25 | 25 | 17 | 8 | 0 | 0 |
| Yarn | 4.19.0 | 25 | 25 | 16 | 7 | 2 | 0 |
| Bun | 1.5.0 | 25 | 24 | 16 | 6 | 2 | 1 |
| uv | 0.14.0 | 25 | 25 | 22 | 2 | 1 | 0 |
| pip | 26.3.1 | 25 | 25 | 24 | 1 | 0 | 0 |
| **Total** | | **150** | **147** | **112** | **28** | **7** | **3** |

All 150 standard cases ran to completion. No case errored in the harness. Raw evidence: [`reports/matrix.json`](matrix.json), [`reports/matrix.csv`](matrix.csv), [`reports/matrix.md`](matrix.md). Historical reproductions: [`reports/known-bugs.json`](known-bugs.json), [`reports/known-bugs.md`](known-bugs.md).

## 1. Current-release violations (3 cases, 2 distinct behaviors)

These are counted as **violations** because a package younger than the configured cooldown was installed with no documented exemption, or because a documented project configuration was not honored. They have **not** been confirmed by upstream maintainers, and no upstream issue was filed.

### 1.1 npm 12.2.3 fails open when `time` metadata is missing (`npm-09`, `npm-10`)

**Cases**

- `npm-09-missing-time`: registry package metadata has no `time` object at all.
- `npm-10-partial-time`: `time` exists for older versions but omits the newest version `1.2.0`.

In both cases the project has `min-release-age=1` in `.npmrc`; fixture `demo` has `1.0.0` at 10 days, `1.1.0` at 2 days, and `1.2.0` at 1 hour. Expected security behavior was fail-closed: do not install a version whose publish age cannot be established. **Actual:** `npm install` exited 0 and installed `demo@1.2.0` (1 hour old).

**Evidence**

- `npm-09`: `returncode=0`, installed `demo@1.2.0`.
- `npm-10`: `returncode=0`, installed `demo@1.2.0`.
- npm's [`min-release-age` docs](https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age) say npm only installs versions available more than the given number of days ago; we found no documented exemption for missing timestamps. Compare with pnpm's explicit [`minimumReleaseAgeIgnoreMissingTime`](https://pnpm.io/settings/dependency-resolution#minimumreleaseageignoremissingtime) setting (default `true`, documented) and Bun's documented ["no `time` passes the gate"](https://bun.com/docs/pm/cli/install#minimum-release-age) rule.
- Other managers failed closed or had explicit docs:
  - Yarn quarantined all versions for `undated`; skipped the undated newest for `partial` and selected `1.1.0`.
  - uv treated undated distributions as unavailable and selected `1.1.0` (or failed when all were undated).
  - pip errored with "does not provide upload-time metadata".
  - pnpm installed `1.2.0` under its documented default `minimumReleaseAgeIgnoreMissingTime: true`; setting it to `false` made resolution fail (`pnpm-10`).

**Impact:** A registry or pull-through mirror that omits `time` metadata bypasses npm's cooldown. Because npm is widely used with private mirrors, this is a meaningful supply-chain gap even though it is fail-open in the client. It is reported as an undocumented violation of the security rule; maintainers may decide to document it or add an ignore/require-time option.

### 1.2 Bun 1.5.0 `bunx` ignores project-level `bunfig.toml` cooldown (`bun-16`)

**Case:** `bun-16-bunx-local-config`

- Project `bunfig.toml` has `[install] minimumReleaseAge = 86400` (1 day) and the local registry URL.
- `bunx demo@latest` is run in the project directory; `BUN_CONFIG_REGISTRY` is set to the same loopback registry so no public registry is contacted.
- Expected: `demo@1.1.0` (2 days old), not `demo@1.2.0` (1 hour old).
- **Actual:** `bunx` exited 0 and printed `1.2.0` (the recent version).

**Evidence check:** this is specific to `bunx` plus project-local config in 1.5.0:

- `bun-02-project-1d`: `bun install` in the same project honors `minimumReleaseAge = 86400` and selects `1.1.0`.
- `bun-25-bunx-cli-flag`: `bunx --minimum-release-age=86400 demo@latest` selects `1.1.0`.
- `bun-16`: project bunfig alone is ignored by `bunx`; it runs `1.2.0`.

Bun's [bunfig docs](https://bun.com/docs/runtime/bunfig) say package-manager commands including `bunx` read global config and that if both global and local `bunfig` exist, Bun loads both with local keys overriding global keys. We did not find a documented exception for `bunx` ignoring local config. The failure is likely because `bunx` resolves in a temporary working directory, but the user-visible result is that a documented project cooldown does not protect `bunx`. This is reported as a violation for human review; no upstream issue was filed.

## 2. Historical known bugs reproduced (separate profile)

Both cases use the historical versions named in the upstream reports and are kept separate from the 150-case current-release matrix.

| Case | Version | Issue | Expected | Actual |
|---|---|---|---|---|
| `known-bun-1.3.14-bunx-flag` | Bun 1.3.14 | [oven-sh/bun#30748](https://github.com/oven-sh/bun/issues/30748) | `bunx --minimum-release-age=3155760000 demo@latest` must fail/no recent output | Exited 0 and printed `1.1.0` (the only/recent fixture version) |
| `known-pnpm-10.17.0-workspace` | pnpm 10.17.0 | [pnpm/pnpm#10008](https://github.com/pnpm/pnpm/issues/10008) | Workspace install must hold back `1.2.0` and install `1.1.0` | Workspace package with `.npmrc shared-workspace-lockfile = false` installed `1.2.0` |

Notes:

- Bun's issue was closed after a linked fix PR, but that PR (`oven-sh/bun#30751`) shows as closed without merge; current Bun 1.5.0 does enforce the CLI flag in `bun-25`, so the 1.3.14 regression serves as a calibration test.
- pnpm closed #10008 after verifying the fixed behavior on pnpm 12.5.1; our current 12.31.0 workspace regression case (`pnpm-24`) selects `1.1.0` and passes. The failure reproduces on 10.17.0 when the install is run from the workspace package directory with package-level `.npmrc shared-workspace-lockfile = false`.

## 3. Documented gaps (7 cases)

These are real policy gaps, but they are not counted as new violations because upstream docs, issue discussion, or public implementation analysis already describe them. Teams relying on a cooldown should still account for them in CI.

| Case | Manager | Behavior | Source / note |
|---|---|---|---|
| `npm-20-lockfile-install` | npm 12.2.3 | Existing `package-lock.json` pinned to 1-hour-old `1.2.0` is installed by `npm install` under `min-release-age=1` | [npm/cli#9281](https://github.com/npm/cli/issues/9281) and npm maintainer discussion: lockfile entries bypass resolution-time age checks |
| `npm-21-lockfile-ci` | npm 12.2.3 | `npm ci` installs the same pinned `1.2.0` verbatim | Same; `npm ci` never resolves |
| `yarn-22-lockfile-install` | Yarn 4.19.0 | Fresh install from existing `yarn.lock` pinned to `1.2.0` installs it under a 1-day `npmMinimalAgeGate` | Yarn's `LockfileResolver` runs before the age-gated resolver; see [public analysis](https://ravenstash.com/blog/minimum-release-age/) and `reports/matrix.json`. Yarn official docs do not state an explicit lockfile exemption; we classify this as a known gap, not a new violation |
| `yarn-23-lockfile-immutable` | Yarn 4.19.0 | `yarn install --immutable` also keeps pinned `1.2.0` | Immutable validates lockfile stability, not that every pinned entry satisfies `npmMinimalAgeGate` |
| `bun-22-lockfile-install` | Bun 1.5.0 | Existing `bun.lock` pinned to `1.2.0` is installed under `minimumReleaseAge = 86400` | Bun docs: "Versions already in `bun.lock` stay as they are" |
| `bun-23-lockfile-frozen` | Bun 1.5.0 | `bun install --frozen-lockfile` likewise installs pinned `1.2.0` | Same documented behavior |
| `uv-18-frozen-lockfile-bypass` | uv 0.14.0 | `uv lock` without cutoff pins `1.2.0`; `uv sync --frozen` with `UV_EXCLUDE_NEWER=1d` installs `1.2.0` | `exclude-newer` is a resolution option; frozen sync does not resolve. `uv lock --exclude-newer 1d` followed by `uv sync --frozen` selects `1.1.0` (`uv-19`); non-frozen `uv sync` re-resolves. See [uv resolution docs](https://docs.astral.sh/uv/concepts/resolution#reproducible-resolutions) |

By contrast:

- pnpm 12.31.0 rejects both violating lockfile entries on `pnpm install` and `pnpm install --frozen-lockfile` (`pnpm-21`, `pnpm-22`); the error names the offending version and cutoff.
- pip rejects pinned recent requirements in a requirements file (`pip-17`) and fails closed on missing upload-time metadata (`pip-09`, `pip-10`).
- uv fails closed for undated artifacts unless explicitly opted out with `--exclude-newer-package …=false` (`uv-09`, `uv-10`).
- npm's lockfile gap is consistent with the general ecosystem pattern that lockfiles bypass resolution-time checks; the practical mitigation is a lockfile-diff age check in CI.

## 4. Documented behavior, defaults, and configuration channels

The 28 `documented_behavior` cases verify intended bypasses and configuration mechanisms rather than uncovering bugs:

- **Exclusions** work for npm (`min-release-age-exclude`, CLI + scope glob), pnpm (`minimumReleaseAgeExclude` name/version/glob), Yarn (`npmPreapprovedPackages` name/glob/version/scope-gated `npmScopes` override), Bun (`minimumReleaseAgeExcludes` name/version and CLI exclude), and uv (`--exclude-newer-package demo=false`). Excluding one package leaves other packages gated in multi-package fixtures (npm-22, Yarn-24, Bun-21, uv-23).
- **Yarn `--no-time-gate`** on `yarn add` is a documented single-command bypass and installs the recent version (`yarn-17`).
- **pip direct wheel URL** bypasses `--uploaded-prior-to` because that flag only applies to indexes with upload-time metadata (`pip-22`), as documented.
- **pnpm `.npmrc` policy settings are ignored** for non-auth/registry/TLS/proxy settings; placing `minimum-release-age=0` in `.npmrc` did not disable the default 1-day gate (`pnpm-14`).
- **Default gates differ**: pnpm 12 defaults `minimumReleaseAge` to 1440 minutes; Yarn 4.19 defaults `npmMinimalAgeGate` to 1 day; npm, Bun, uv, and pip default to off. (`pnpm-01`, `yarn-01`, controls in other managers.)
- **Config precedence** held in all tested channels: CLI > environment > project config. Evidence: `npm-11`–`npm-14`, `pnpm-11`–`pnpm-13`, `yarn-11`–`yarn-12`, `bun-12`–`bun-15`, `uv-12`–`uv-17`, `pip-11`–`pip-15`.
- **Transitive dependencies** are enforced by all six managers in both selection and failure cases (`*-07`, `*-08`, and `*-23`/`*-24`).
- **Exec paths** honored cooldowns on current versions: npm `npx` (`npm-19`), pnpm `pnpm dlx` (`pnpm-19`/`20`), Yarn `yarn dlx` (`yarn-20`/`21`), Bun `bunx` CLI flag (`bun-25`), uv `uvx` (`uv-20`/`21`). The only exec/path violation is Bun `bunx` with project config (`bun-16`).
- **Normalized Python names** (`demo-utils`) were handled under cooldown by uv and pip; scoped npm names (`@probe/scoped`) were handled by all JS managers.
- **Invalid config values** fail closed for uv (`--exclude-newer nonsense`, `uv-25`) and pip (`P1H`, `pip-16`); invalid publish timestamps on a newer package were filtered by npm (`npm-24`) and Bun (`bun-11`).

## 5. Manager notes

- **npm 12.2.3:** Strong coverage across config precedence, exclusions, transitive dependencies, `npx`, and lockfile behavior. Two missing-time fail-open cases are the main finding. `npx` with exact too-new package fails (`npm-25`).
- **pnpm 12.31.0:** All 25 cases matched. Default 1-day gate is active; `minimumReleaseAge: 0` disables it; CLI config overrides; lockfile verification is strict; workspace `shared-workspace-lockfile=false` regression is fixed; missing-time default and strict behavior match docs.
- **Yarn 4.19.0:** All 25 cases matched. Default 1-day gate is active; env/scope overrides and preapproval paths work; missing time fails closed (all undated) or skips undated latest (partial); lockfile immutability does not re-check age (documented gap above).
- **Bun 1.5.0:** 24/25 matched. Numeric and unit CLI/`bunfig` durations work in 1.5.0, invalid timestamps are blocked, exact-version and CLI exclusions work, and `bunx --minimum-release-age` works. The lone violation is `bunx` ignoring project-local `bunfig` cooldown. Bun documents missing-time acceptance; lockfile pins are a documented gap.
- **uv 0.14.0:** All 25 matched. Clean behavior across CLI/env/`uv.toml`/`pyproject.toml`, `uv sync`, `uv lock`, `uvx`, missing upload-time fail-closed and per-package opt-out, and normalized names. Frozen sync bypass is the only documented gap.
- **pip 26.3.1:** All 25 matched. Clean behavior across CLI/config/env precedence, RFC 3339 and `P<n>D` cutoffs, requirements files, `--no-deps`, download/wheel paths, transitive deps, and missing upload-time errors. Direct URL bypass is documented.

## 6. Assessment against the project's success and kill criteria

- **150 cases:** reached (25 per manager).
- **Known bugs flagged:** 2 historical known-bug regressions reproduced (Bun `bunx` flag no-op; pnpm workspace option bug), and the harness would flag them by exit/version assertions.
- **Undocumented current violations:** 2 distinct behaviors across 3 cases (npm missing-time fail-open; Bun `bunx` local-config gap). This meets the "at least two undocumented violations" threshold in the original project proposal if the two npm cases are counted together as one behavior, but it is a narrow, harness-observed result. External maintainer confirmation (the proposal's other success condition) has **not** been obtained.
- **Retroactive local gate:** Per `GATE_PROTOCOL.md` ("Note on earlier batches"), the local measurable criteria are checked automatically by `experiments/check_gate.py` into `reports/gate.json` against the pre-registered rules in `GATE.md`; the excluded external maintainer-confirmation/adoption clause is not part of the gate. Recomputed from checked-in rows: 150 cases (25 per manager), 2 distinct undocumented current violation behaviors across 3 cases and 2 managers, and 2 historical known-bug reproductions.
- **Scope honesty:** This is a synthetic conformance harness, not a full registry implementation. Results are tied to the pinned versions dated 2026-12-27. The Yarn lockfile gap is supported by public analysis rather than an explicit official exemption; it is classified as a documented gap rather than a new violation. No upstream issue or PR was filed automatically.

## 7. Reproduction

```bash
uv run cooldown-proof report --db artifacts/cooldown-proof.sqlite --json-out reports/matrix.json --csv-out reports/matrix.csv --md-out reports/matrix.md
uv run cooldown-proof report --db artifacts/known-bugs.sqlite --json-out reports/known-bugs.json --csv-out reports/known-bugs.csv --md-out reports/known-bugs.md
uv run pytest -q
```
