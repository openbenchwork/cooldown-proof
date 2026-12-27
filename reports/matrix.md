# cooldown-proof matrix

Generated: 2026-12-27T04:42:51.341228+00:00  
Run: 1  
Status: completed  
Total cases: 150

## Summary

Status: `matched`=147, `violation`=3

Classification: `conformant`=112, `documented_behavior`=28, `documented_gap`=7, `violation`=3

| Manager | Version | Total | Matched | Violation | Known bug | Error |
|---|---|---:|---:|---:|---:|---:|
| bun | 1.5.0 | 25 | 24 | 1 | 0 | 0 |
| npm | 12.2.3 | 25 | 23 | 2 | 0 | 0 |
| pip | 26.3.1 | 25 | 25 | 0 | 0 | 0 |
| pnpm | 12.31.0 | 25 | 25 | 0 | 0 | 0 |
| uv | 0.14.0 | 25 | 25 | 0 | 0 | 0 |
| yarn | 4.19.0 | 25 | 25 | 0 | 0 | 0 |

## Findings and exemptions

| Case | Manager | Dimension | Status | Classification | Expected | Actual | Detail | Source |
|---|---|---|---|---|---|---|---|---|
| bun-09-missing-time | bun | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://bun.com/docs/pm/cli/install#minimum-release-age — Docs: a version with no time in the registry passes the gate. |
| bun-10-partial-missing-time | bun | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://bun.com/docs/pm/cli/install#minimum-release-age — Docs: missing time passes the gate. |
| bun-16-bunx-local-config | bun | exec | violation | violation | stdout=1.1.0 | rc=0; stdout=1.2.0 | stdout missing '1.1.0' | https://bun.com/docs/runtime/bunfig — Bunfig docs say local bunfig is loaded by package-manager commands including bunx and overrides global. |
| bun-17-exclude-name | bun | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://bun.com/docs/pm/cli/install#minimum-release-age — Documented package-name exemption. |
| bun-18-exclude-version | bun | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://bun.com/docs/pm/cli/install#minimum-release-age — Documented name@version exemption. |
| bun-19-exclude-cli | bun | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://bun.com/docs/pm/cli/install#minimum-release-age — Documented CLI exclusion flag. |
| bun-21-multi-exclude-target | bun | exclusion | matched | documented_behavior | demo==1.2.0; other==1.0.0 | rc=0; demo==1.2.0; other==1.0.0 | matched | https://bun.com/docs/pm/cli/install#minimum-release-age |
| bun-22-lockfile-install | bun | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://bun.com/docs/pm/cli/install#minimum-release-age — Docs: the gate applies when Bun resolves a version; versions already in bun.lock stay as they are. |
| bun-23-lockfile-frozen | bun | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://bun.com/docs/pm/cli/install#minimum-release-age — Same documented lockfile exemption under --frozen-lockfile. |
| npm-09-missing-time | npm | metadata | violation | violation | fail | rc=0; demo==1.2.0 | expected failure, got rc=0 | https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age — npm docs do not exempt undated packages; fail-closed is the expected security behavior. |
| npm-10-partial-time | npm | metadata | violation | violation | fail | rc=0; demo==1.2.0 | expected failure, got rc=0 | https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age — Time map omits only 1.2.0; docs do not document passing undated versions. |
| npm-15-exclude-name | npm | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age — Documented package exclusion; other packages remain gated (see npm-22). |
| npm-16-exclude-scope-glob | npm | exclusion | matched | documented_behavior | @probe/scoped==1.1.0 | rc=0; @probe/scoped==1.1.0 | matched | https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age — Documented minimatch-style pattern exemption. |
| npm-18-exclude-cli | npm | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age — Documented --min-release-age-exclude flag. |
| npm-20-lockfile-install | npm | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://github.com/npm/cli/issues/9281 — npm reuses lockfile resolution; npm/cli#9281 documents that npm ci/install do not re-check age. |
| npm-21-lockfile-ci | npm | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://github.com/npm/cli/issues/9281 — npm ci installs lockfile verbatim without resolution. |
| npm-22-multi-exclude-target | npm | exclusion | matched | documented_behavior | demo==1.2.0; other==1.0.0 | rc=0; demo==1.2.0; other==1.0.0 | matched | https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age — Only excluded package bypasses; other package remains gated. |
| pip-22-direct-url-exemption | pip | exemption | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-uploaded-prior-to — Docs: uploaded-prior-to is only effective with indexes providing upload-time metadata; direct wheel URL bypasses. |
| pnpm-09-missing-time-default | pnpm | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://pnpm.io/settings/dependency-resolution#minimumreleaseageignoremissingtime — pnpm documents minimumReleaseAgeIgnoreMissingTime default true. |
| pnpm-13-cli-disable | pnpm | config | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://pnpm.io/settings/dependency-resolution#minimumreleaseage |
| pnpm-14-npmrc-ignored | pnpm | config | matched | documented_behavior | demo==1.1.0 | rc=0; demo==1.1.0 | matched | https://pnpm.io/settings/dependency-resolution#minimumreleaseage — pnpm settings docs: only auth/registry/TLS/proxy settings are read from .npmrc. |
| pnpm-15-exclude-name | pnpm | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://pnpm.io/settings/dependency-resolution#minimumreleaseageexclude — Documented package-name exemption. |
| pnpm-16-exclude-version | pnpm | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://pnpm.io/settings/dependency-resolution#minimumreleaseageexclude — Documented version-specific exemption. |
| pnpm-18-exclude-scope-glob | pnpm | exclusion | matched | documented_behavior | @probe/scoped==1.1.0 | rc=0; @probe/scoped==1.1.0 | matched | https://pnpm.io/settings/dependency-resolution#minimumreleaseageexclude — Documented pattern exemption. |
| pnpm-20-dlx-cli-disable | pnpm | exec | matched | documented_behavior | stdout=1.1.0 | rc=0; stdout=1.1.0 | matched | https://pnpm.io/settings/dependency-resolution#minimumreleaseage |
| pnpm-25-partial-missing-time | pnpm | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://pnpm.io/settings/dependency-resolution#minimumreleaseageignoremissingtime — Docs: when time dates only some versions, undated selected version skips check. |
| uv-10-missing-time-optout | uv | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://docs.astral.sh/uv/reference/settings/#exclude-newer — Documented per-package opt-out for indexes without upload-time. |
| uv-18-frozen-lockfile-bypass | uv | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://docs.astral.sh/uv/concepts/resolution/#reproducible-resolutions — uv exclude-newer applies to resolution; frozen sync installs locked artifact without resolving. |
| uv-23-multi-exclude-target | uv | exclusion | matched | documented_behavior | demo==1.2.0; other==1.0.0 | rc=0; demo==1.2.0; other==1.0.0 | matched | https://docs.astral.sh/uv/reference/settings/#exclude-newer |
| yarn-13-exclude-name | yarn | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://v4.yarnpkg.com/configuration/yarnrc#npmPreapprovedPackages — Documented preapproval exemption. |
| yarn-14-exclude-glob | yarn | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://v4.yarnpkg.com/configuration/yarnrc#npmPreapprovedPackages — Documented pattern exemption. |
| yarn-15-exclude-version | yarn | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://v4.yarnpkg.com/configuration/yarnrc#npmPreapprovedPackages — Documented descriptor exemption. |
| yarn-17-yarn-add-no-time-gate | yarn | exec | matched | documented_behavior | demo==1.1.0 | rc=0; demo==1.1.0 | matched | https://v4.yarnpkg.com/configuration/yarnrc#npmMinimalAgeGate — Documented explicit single-command bypass. |
| yarn-19-scope-gate-override | yarn | config | matched | documented_behavior | @probe/scoped==1.1.0 | rc=0; @probe/scoped==1.1.0 | matched | https://v4.yarnpkg.com/configuration/yarnrc#npmMinimalAgeGate — Yarn 4.17+ documents per-scope gate overrides. |
| yarn-21-dlx-exempt | yarn | exec | matched | documented_behavior | stdout=1.1.0 | rc=0; stdout= KiB). / ➤ YN0000: └ Completed / ➤ YN0000: ┌ Link step / ➤ YN0000: └ Completed / ➤ YN0000: · Done in 0s 136ms /  / 1.1.0 | matched | https://v4.yarnpkg.com/configuration/yarnrc#npmMinimalAgeGate |
| yarn-22-lockfile-install | yarn | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://ravenstash.com/blog/minimum-release-age/ — Public analysis and Yarn resolver order show LockfileResolver runs before age-gated resolver; immutable only prevents lockfile changes. |
| yarn-23-lockfile-immutable | yarn | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 | matched | https://ravenstash.com/blog/minimum-release-age/ — Immutable installs validate lockfile stability, not that every pinned version satisfies the age gate. |
| yarn-24-multi-exclude-target | yarn | exclusion | matched | documented_behavior | demo==1.2.0; other==1.0.0 | rc=0; demo==1.2.0; other==1.0.0 | matched | https://v4.yarnpkg.com/configuration/yarnrc#npmMinimalAgeGate |

## Full matrix

| Case | Manager | Dimension | Status | Classification | Expected | Actual |
|---|---|---|---|---|---|---|
| bun-01-control-off | bun | control | matched | conformant | demo==1.2.0 | rc=0; demo==1.2.0 |
| bun-02-project-1d | bun | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| bun-03-project-7d | bun | enforcement | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| bun-04-exact-old-allowed | bun | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| bun-05-exact-recent-blocked | bun | enforcement | matched | conformant | fail | rc=1; stdout=bun install v1.5.0 (9749a871a) |
| bun-06-boundary | bun | boundary | matched | conformant | boundary==1.0.0 | rc=0; boundary==1.0.0 |
| bun-07-transitive-select | bun | transitive | matched | conformant | child==1.0.0; root==1.0.0 | rc=0; child==1.0.0; root==1.0.0 |
| bun-08-transitive-only-recent-child | bun | transitive | matched | conformant | fail | rc=1; stdout=bun install v1.5.0 (9749a871a) |
| bun-09-missing-time | bun | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| bun-10-partial-missing-time | bun | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| bun-11-invalid-time | bun | metadata | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| bun-12-cli-numeric | bun | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| bun-13-cli-unit | bun | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| bun-14-bunfig-unit | bun | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| bun-15-global-config | bun | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| bun-16-bunx-local-config | bun | exec | violation | violation | stdout=1.1.0 | rc=0; stdout=1.2.0 |
| bun-17-exclude-name | bun | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| bun-18-exclude-version | bun | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| bun-19-exclude-cli | bun | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| bun-20-scoped-control | bun | enforcement | matched | conformant | @probe/scoped==1.0.0 | rc=0; @probe/scoped==1.0.0 |
| bun-21-multi-exclude-target | bun | exclusion | matched | documented_behavior | demo==1.2.0; other==1.0.0 | rc=0; demo==1.2.0; other==1.0.0 |
| bun-22-lockfile-install | bun | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 |
| bun-23-lockfile-frozen | bun | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 |
| bun-24-transitive-recent-root | bun | transitive | matched | conformant | fail | rc=1; stdout=bun install v1.5.0 (9749a871a) |
| bun-25-bunx-cli-flag | bun | exec | matched | conformant | stdout=1.1.0 | rc=0; stdout=1.1.0 |
| npm-01-control-off | npm | control | matched | conformant | demo==1.2.0 | rc=0; demo==1.2.0 |
| npm-02-project-cooldown | npm | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| npm-03-seven-day-cooldown | npm | enforcement | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| npm-04-exact-old-allowed | npm | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| npm-05-exact-recent-blocked | npm | enforcement | matched | conformant | fail | rc=1 |
| npm-06-boundary | npm | boundary | matched | conformant | boundary==1.0.0 | rc=0; boundary==1.0.0 |
| npm-07-transitive-select | npm | transitive | matched | conformant | child==1.0.0; root==1.0.0 | rc=0; child==1.0.0; root==1.0.0 |
| npm-08-transitive-only-recent-child | npm | transitive | matched | conformant | fail | rc=1 |
| npm-09-missing-time | npm | metadata | violation | violation | fail | rc=0; demo==1.2.0 |
| npm-10-partial-time | npm | metadata | violation | violation | fail | rc=0; demo==1.2.0 |
| npm-11-env-config | npm | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| npm-12-cli-config | npm | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| npm-13-precedence-cli | npm | config | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| npm-14-precedence-env | npm | config | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| npm-15-exclude-name | npm | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| npm-16-exclude-scope-glob | npm | exclusion | matched | documented_behavior | @probe/scoped==1.1.0 | rc=0; @probe/scoped==1.1.0 |
| npm-17-scoped-control | npm | enforcement | matched | conformant | @probe/scoped==1.0.0 | rc=0; @probe/scoped==1.0.0 |
| npm-18-exclude-cli | npm | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| npm-19-npx-gate | npm | exec | matched | conformant | stdout=1.0.0 | rc=0; stdout=1.0.0 |
| npm-20-lockfile-install | npm | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 |
| npm-21-lockfile-ci | npm | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 |
| npm-22-multi-exclude-target | npm | exclusion | matched | documented_behavior | demo==1.2.0; other==1.0.0 | rc=0; demo==1.2.0; other==1.0.0 |
| npm-23-transitive-recent-root | npm | transitive | matched | conformant | fail | rc=1 |
| npm-24-invalid-time | npm | metadata | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| npm-25-npx-exact-recent | npm | exec | matched | conformant | fail | rc=1 |
| pip-01-control-off | pip | control | matched | conformant | demo==1.2.0 | rc=0; demo==1.2.0 |
| pip-02-cli-1d | pip | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pip-03-cli-3d | pip | enforcement | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| pip-04-exact-old-allowed | pip | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pip-05-exact-recent-blocked | pip | enforcement | matched | conformant | fail | rc=1; stdout=Looking in indexes: http://127.0.0.1:43993/simple |
| pip-06-boundary | pip | boundary | matched | conformant | boundary==1.0.0 | rc=0; boundary==1.0.0 |
| pip-07-transitive-select | pip | transitive | matched | conformant | child==1.0.0; root==1.0.0 | rc=0; child==1.0.0; root==1.0.0 |
| pip-08-transitive-only-recent-child | pip | transitive | matched | conformant | fail | rc=1; stdout=king in indexes: http://127.0.0.1:37433/simple / Collecting root /   Downloading root-1.0.0-py3-none-any.whl (969 bytes) |
| pip-09-missing-time | pip | metadata | matched | conformant | fail | rc=1; stdout=Looking in indexes: http://127.0.0.1:36379/simple |
| pip-10-partial-time | pip | metadata | matched | conformant | fail | rc=1; stdout=Looking in indexes: http://127.0.0.1:34069/simple |
| pip-11-env-config | pip | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pip-12-config-file | pip | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pip-13-precedence-cli-env | pip | config | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| pip-14-precedence-cli-config | pip | config | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| pip-15-iso-timestamp | pip | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pip-16-invalid-duration | pip | error | matched | conformant | fail | rc=2 |
| pip-17-requirements-pinned-recent | pip | lockfile | matched | conformant | fail | rc=1; stdout=Looking in indexes: http://127.0.0.1:39975/simple |
| pip-18-no-deps-recent | pip | enforcement | matched | conformant | fail | rc=1; stdout=Looking in indexes: http://127.0.0.1:42317/simple |
| pip-19-download | pip | exec | matched | conformant | wheel=demo-1.1.0 | rc=0; wheels=demo-1.1.0-py3-none-any.whl |
| pip-20-normalized-name | pip | enforcement | matched | conformant | demo-utils==1.0.0 | rc=0; demo-utils==1.0.0 |
| pip-21-transitive-recent-root | pip | transitive | matched | conformant | fail | rc=1; stdout=Looking in indexes: http://127.0.0.1:44091/simple |
| pip-22-direct-url-exemption | pip | exemption | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| pip-23-wheel | pip | exec | matched | conformant | wheel=demo-1.1.0 | rc=0; wheels=demo-1.1.0-py3-none-any.whl |
| pip-24-multi-packages | pip | enforcement | matched | conformant | demo==1.1.0; other==1.0.0 | rc=0; demo==1.1.0; other==1.0.0 |
| pip-25-requirements-unpinned | pip | lockfile | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pnpm-01-default-gate | pnpm | default | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pnpm-02-control-off | pnpm | control | matched | conformant | demo==1.2.0 | rc=0; demo==1.2.0 |
| pnpm-03-seven-day-cooldown | pnpm | enforcement | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| pnpm-04-exact-old-allowed | pnpm | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pnpm-05-exact-recent-blocked | pnpm | enforcement | matched | conformant | fail | rc=1 |
| pnpm-06-boundary | pnpm | boundary | matched | conformant | boundary==1.0.0 | rc=0; boundary==1.0.0 |
| pnpm-07-transitive-select | pnpm | transitive | matched | conformant | child==1.0.0; root==1.0.0 | rc=0; child==1.0.0; root==1.0.0 |
| pnpm-08-transitive-only-recent-child | pnpm | transitive | matched | conformant | fail | rc=1; stdout=tent-addressable store is at: /work/node_modules/.pnpm-store/v11 /   Virtual store is at:             node_modules/.pnpm |
| pnpm-09-missing-time-default | pnpm | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| pnpm-10-missing-time-strict | pnpm | metadata | matched | conformant | fail | rc=1 |
| pnpm-11-env-config | pnpm | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pnpm-12-cli-config | pnpm | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pnpm-13-cli-disable | pnpm | config | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| pnpm-14-npmrc-ignored | pnpm | config | matched | documented_behavior | demo==1.1.0 | rc=0; demo==1.1.0 |
| pnpm-15-exclude-name | pnpm | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| pnpm-16-exclude-version | pnpm | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| pnpm-17-scoped-control | pnpm | enforcement | matched | conformant | @probe/scoped==1.0.0 | rc=0; @probe/scoped==1.0.0 |
| pnpm-18-exclude-scope-glob | pnpm | exclusion | matched | documented_behavior | @probe/scoped==1.1.0 | rc=0; @probe/scoped==1.1.0 |
| pnpm-19-dlx-gate | pnpm | exec | matched | conformant | stdout=1.0.0 | rc=0; stdout=1.0.0 |
| pnpm-20-dlx-cli-disable | pnpm | exec | matched | documented_behavior | stdout=1.1.0 | rc=0; stdout=1.1.0 |
| pnpm-21-lockfile-install | pnpm | lockfile | matched | conformant | fail | rc=1; stdout=Progress: resolved 1, reused 0, downloaded 0, added 0 / ✗ Lockfile failed supply-chain policy check (1/1 entry in 5ms) |
| pnpm-22-lockfile-frozen | pnpm | lockfile | matched | conformant | fail | rc=1; stdout=Progress: resolved 1, reused 0, downloaded 0, added 0 / ✗ Lockfile failed supply-chain policy check (1/1 entry in 6ms) |
| pnpm-23-transitive-recent-root | pnpm | transitive | matched | conformant | fail | rc=1; stdout=tent-addressable store is at: /work/node_modules/.pnpm-store/v11 /   Virtual store is at:             node_modules/.pnpm |
| pnpm-24-workspace-shared-lockfile-false | pnpm | workspace | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| pnpm-25-partial-missing-time | pnpm | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| uv-01-control-off | uv | control | matched | conformant | demo==1.2.0 | rc=0; demo==1.2.0 |
| uv-02-cli-1d | uv | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| uv-03-cli-7d | uv | enforcement | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| uv-04-exact-old-allowed | uv | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| uv-05-exact-recent-blocked | uv | enforcement | matched | conformant | fail | rc=1 |
| uv-06-boundary | uv | boundary | matched | conformant | boundary==1.0.0 | rc=0; boundary==1.0.0 |
| uv-07-transitive-select | uv | transitive | matched | conformant | child==1.0.0; root==1.0.0 | rc=0; child==1.0.0; root==1.0.0 |
| uv-08-transitive-only-recent-child | uv | transitive | matched | conformant | fail | rc=1 |
| uv-09-missing-time | uv | metadata | matched | conformant | fail | rc=1 |
| uv-10-missing-time-optout | uv | metadata | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| uv-11-partial-time | uv | metadata | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| uv-12-env-config | uv | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| uv-13-uv-toml | uv | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| uv-14-precedence-cli | uv | config | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| uv-15-precedence-env | uv | config | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| uv-16-sync-pyproject-config | uv | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| uv-17-sync-env-config | uv | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| uv-18-frozen-lockfile-bypass | uv | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 |
| uv-19-lock-then-sync | uv | lockfile | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| uv-20-uvx-env | uv | exec | matched | conformant | stdout=1.0.0 | rc=0; stdout=1.0.0 |
| uv-21-uvx-off | uv | exec | matched | conformant | stdout=1.1.0 | rc=0; stdout=1.1.0 |
| uv-22-normalized-name | uv | enforcement | matched | conformant | demo-utils==1.0.0 | rc=0; demo-utils==1.0.0 |
| uv-23-multi-exclude-target | uv | exclusion | matched | documented_behavior | demo==1.2.0; other==1.0.0 | rc=0; demo==1.2.0; other==1.0.0 |
| uv-24-transitive-recent-root | uv | transitive | matched | conformant | fail | rc=1 |
| uv-25-invalid-duration | uv | error | matched | conformant | fail | rc=2 |
| yarn-01-default-gate | yarn | default | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| yarn-02-control-off | yarn | control | matched | conformant | demo==1.2.0 | rc=0; demo==1.2.0 |
| yarn-03-seven-day-cooldown | yarn | enforcement | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| yarn-04-exact-old-allowed | yarn | enforcement | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| yarn-05-exact-recent-blocked | yarn | enforcement | matched | conformant | fail | rc=1; stdout=2.0: All versions satisfying "1.2.0" are quarantined / ➤ YN0000: └ Completed / ➤ YN0000: · Failed with errors in 0s 19ms |
| yarn-06-boundary | yarn | boundary | matched | conformant | boundary==1.0.0 | rc=0; boundary==1.0.0 |
| yarn-07-transitive-select | yarn | transitive | matched | conformant | child==1.0.0; root==1.0.0 | rc=0; child==1.0.0; root==1.0.0 |
| yarn-08-transitive-only-recent-child | yarn | transitive | matched | conformant | fail | rc=1; stdout=.0: All versions satisfying "^1.0.0" are quarantined / ➤ YN0000: └ Completed / ➤ YN0000: · Failed with errors in 0s 61ms |
| yarn-09-missing-time | yarn | metadata | matched | conformant | fail | rc=1; stdout=.0: All versions satisfying "^1.0.0" are quarantined / ➤ YN0000: └ Completed / ➤ YN0000: · Failed with errors in 0s 18ms |
| yarn-10-partial-time | yarn | metadata | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| yarn-11-env-gate-on | yarn | config | matched | conformant | demo==1.1.0 | rc=0; demo==1.1.0 |
| yarn-12-env-override | yarn | config | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| yarn-13-exclude-name | yarn | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| yarn-14-exclude-glob | yarn | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| yarn-15-exclude-version | yarn | exclusion | matched | documented_behavior | demo==1.2.0 | rc=0; demo==1.2.0 |
| yarn-16-yarn-add-gate | yarn | exec | matched | conformant | demo==1.0.0 | rc=0; demo==1.0.0 |
| yarn-17-yarn-add-no-time-gate | yarn | exec | matched | documented_behavior | demo==1.1.0 | rc=0; demo==1.1.0 |
| yarn-18-scoped-control | yarn | enforcement | matched | conformant | @probe/scoped==1.0.0 | rc=0; @probe/scoped==1.0.0 |
| yarn-19-scope-gate-override | yarn | config | matched | documented_behavior | @probe/scoped==1.1.0 | rc=0; @probe/scoped==1.1.0 |
| yarn-20-dlx-gate | yarn | exec | matched | conformant | stdout=1.0.0 | rc=0; stdout= KiB). / ➤ YN0000: └ Completed / ➤ YN0000: ┌ Link step / ➤ YN0000: └ Completed / ➤ YN0000: · Done in 0s 135ms /  / 1.0.0 |
| yarn-21-dlx-exempt | yarn | exec | matched | documented_behavior | stdout=1.1.0 | rc=0; stdout= KiB). / ➤ YN0000: └ Completed / ➤ YN0000: ┌ Link step / ➤ YN0000: └ Completed / ➤ YN0000: · Done in 0s 136ms /  / 1.1.0 |
| yarn-22-lockfile-install | yarn | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 |
| yarn-23-lockfile-immutable | yarn | lockfile | matched | documented_gap | demo==1.2.0 | rc=0; demo==1.2.0 |
| yarn-24-multi-exclude-target | yarn | exclusion | matched | documented_behavior | demo==1.2.0; other==1.0.0 | rc=0; demo==1.2.0; other==1.0.0 |
| yarn-25-transitive-recent-root | yarn | transitive | matched | conformant | fail | rc=1; stdout=.0: All versions satisfying "^1.0.0" are quarantined / ➤ YN0000: └ Completed / ➤ YN0000: · Failed with errors in 0s 19ms |
