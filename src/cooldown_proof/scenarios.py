from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from .pypi_registry import PyPackage, PyRelease
from .registry import NpmPackage, NpmRelease

NPM_DOC = "https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age"
NPM_LOCK_DOC = "https://github.com/npm/cli/issues/9281"
PNPM_DOC = "https://pnpm.io/settings/dependency-resolution#minimumreleaseage"
PNPM_EXCLUDE_DOC = "https://pnpm.io/settings/dependency-resolution#minimumreleaseageexclude"
PNPM_MISSING_DOC = "https://pnpm.io/settings/dependency-resolution#minimumreleaseageignoremissingtime"
PNPM_ISSUE = "https://github.com/pnpm/pnpm/issues/10008"
YARN_DOC = "https://v4.yarnpkg.com/configuration/yarnrc#npmMinimalAgeGate"
YARN_EXEMPT_DOC = "https://v4.yarnpkg.com/configuration/yarnrc#npmPreapprovedPackages"
YARN_LOCK_DOC = "https://ravenstash.com/blog/minimum-release-age/"
BUN_DOC = "https://bun.com/docs/pm/cli/install#minimum-release-age"
BUN_FIG_DOC = "https://bun.com/docs/runtime/bunfig"
BUN_BUNX_ISSUE = "https://github.com/oven-sh/bun/issues/30748"
UV_DOC = "https://docs.astral.sh/uv/reference/settings/#exclude-newer"
UV_RES_DOC = "https://docs.astral.sh/uv/concepts/resolution/#reproducible-resolutions"
PIP_DOC = "https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-uploaded-prior-to"
COOLDOWNS_REF = "https://cooldowns.dev/"

MANAGERS = ("npm", "pnpm", "yarn", "bun", "uv", "pip")


@dataclass(frozen=True)
class Case:
    id: str
    title: str
    dimension: str
    fixture: str
    setup: str
    runner: str
    manager: str = ""
    expect_success: bool = True
    expected_versions: tuple[tuple[str, str], ...] = ()
    forbidden_versions: tuple[tuple[str, str], ...] = ()
    expected_stdout: tuple[str, ...] = ()
    forbidden_stdout: tuple[str, ...] = ()
    expected_wheels: tuple[str, ...] = ()
    forbidden_wheels: tuple[str, ...] = ()
    classification: str = "conformant"
    doc_url: str = ""
    note: str = ""
    requirement: str | None = None
    dep_range: str | None = None
    prime: bool = False
    historical: bool = False
    known_bug_issue: str = ""


def _npm_packages(fixture: str, now: datetime) -> dict[str, NpmPackage]:
    def rel(version: str, delta: timedelta, deps: dict[str, str] | None = None) -> NpmRelease:
        return NpmRelease(version, now - delta, deps or {})

    if fixture == "demo":
        return {
            "demo": NpmPackage(
                "demo",
                (
                    rel("1.0.0", timedelta(days=10)),
                    rel("1.1.0", timedelta(days=2)),
                    rel("1.2.0", timedelta(hours=1)),
                ),
                bin_name="demo",
            )
        }
    if fixture == "demo_simple":
        return {
            "demo": NpmPackage(
                "demo",
                (rel("1.0.0", timedelta(days=10)), rel("1.1.0", timedelta(hours=1))),
                bin_name="demo",
            )
        }
    if fixture == "boundary":
        return {
            "boundary": NpmPackage(
                "boundary",
                (rel("1.0.0", timedelta(hours=25)), rel("1.1.0", timedelta(hours=23))),
            )
        }
    if fixture == "undated":
        return {
            "demo": NpmPackage(
                "demo",
                (
                    rel("1.0.0", timedelta(days=10)),
                    rel("1.1.0", timedelta(days=2)),
                    rel("1.2.0", timedelta(hours=1)),
                ),
                include_time=False,
                bin_name="demo",
            )
        }
    if fixture == "partial":
        return {
            "demo": NpmPackage(
                "demo",
                (
                    rel("1.0.0", timedelta(days=10)),
                    rel("1.1.0", timedelta(days=2)),
                    rel("1.2.0", timedelta(hours=1)),
                ),
                missing_time_versions=frozenset({"1.2.0"}),
                bin_name="demo",
            )
        }
    if fixture == "invalid_time":
        return {
            "demo": NpmPackage(
                "demo",
                (
                    rel("1.0.0", timedelta(days=10)),
                    rel("1.1.0", timedelta(days=2)),
                    rel("1.2.0", timedelta(hours=1)),
                ),
                time_overrides=(("1.2.0", "not-a-date"),),
                bin_name="demo",
            )
        }
    if fixture == "scoped":
        return {
            "@probe/scoped": NpmPackage(
                "@probe/scoped",
                (rel("1.0.0", timedelta(days=10)), rel("1.1.0", timedelta(hours=1))),
            )
        }
    if fixture == "utils":
        return {
            "demo-utils": NpmPackage(
                "demo-utils",
                (rel("1.0.0", timedelta(days=10)), rel("1.1.0", timedelta(hours=1))),
            )
        }
    if fixture == "demo_other":
        return {
            "demo": NpmPackage(
                "demo",
                (
                    rel("1.0.0", timedelta(days=10)),
                    rel("1.1.0", timedelta(days=2)),
                    rel("1.2.0", timedelta(hours=1)),
                ),
                bin_name="demo",
            ),
            "other": NpmPackage(
                "other",
                (rel("1.0.0", timedelta(days=10)), rel("1.1.0", timedelta(hours=1))),
            ),
        }
    if fixture == "root_child":
        return {
            "root": NpmPackage(
                "root",
                (
                    rel("1.0.0", timedelta(days=10), {"child": "^1.0.0"}),
                    rel("1.1.0", timedelta(hours=1), {"child": "^1.0.0"}),
                ),
            ),
            "child": NpmPackage(
                "child",
                (rel("1.0.0", timedelta(days=10)), rel("1.1.0", timedelta(hours=1))),
            ),
        }
    if fixture == "root_recent_child":
        return {
            "root": NpmPackage(
                "root",
                (rel("1.0.0", timedelta(days=10), {"child": "^1.0.0"}),),
            ),
            "child": NpmPackage("child", (rel("1.0.0", timedelta(hours=1)),)),
        }
    if fixture == "root_only_recent":
        return {
            "root": NpmPackage(
                "root",
                (rel("1.0.0", timedelta(hours=1), {"child": "^1.0.0"}),),
            ),
            "child": NpmPackage("child", (rel("1.0.0", timedelta(days=10)),)),
        }
    raise KeyError(f"unknown npm fixture: {fixture}")


def _py_packages(fixture: str, now: datetime) -> dict[str, PyPackage]:
    def rel(version: str, delta: timedelta, requires: tuple[str, ...] = ()) -> PyRelease:
        return PyRelease(version, now - delta, requires)

    if fixture in ("demo", "demo_simple"):
        releases = (
            (rel("1.0.0", timedelta(days=10)), rel("1.1.0", timedelta(hours=1)))
            if fixture == "demo_simple"
            else (
                rel("1.0.0", timedelta(days=10)),
                rel("1.1.0", timedelta(days=2)),
                rel("1.2.0", timedelta(hours=1)),
            )
        )
        return {"demo": PyPackage("demo", releases)}
    if fixture == "boundary":
        return {
            "boundary": PyPackage(
                "boundary",
                (rel("1.0.0", timedelta(hours=25)), rel("1.1.0", timedelta(hours=23))),
            )
        }
    if fixture == "undated":
        return {
            "demo": PyPackage(
                "demo",
                (
                    rel("1.0.0", timedelta(days=10)),
                    rel("1.1.0", timedelta(days=2)),
                    rel("1.2.0", timedelta(hours=1)),
                ),
                include_time=False,
            )
        }
    if fixture == "partial":
        return {
            "demo": PyPackage(
                "demo",
                (
                    rel("1.0.0", timedelta(days=10)),
                    rel("1.1.0", timedelta(days=2)),
                    rel("1.2.0", timedelta(hours=1)),
                ),
                missing_time_versions=frozenset({"1.2.0"}),
            )
        }
    if fixture == "utils":
        return {
            "demo-utils": PyPackage(
                "demo-utils",
                (rel("1.0.0", timedelta(days=10)), rel("1.1.0", timedelta(hours=1))),
            )
        }
    if fixture == "demo_other":
        return {
            "demo": PyPackage(
                "demo",
                (
                    rel("1.0.0", timedelta(days=10)),
                    rel("1.1.0", timedelta(days=2)),
                    rel("1.2.0", timedelta(hours=1)),
                ),
            ),
            "other": PyPackage(
                "other",
                (rel("1.0.0", timedelta(days=10)), rel("1.1.0", timedelta(hours=1))),
            ),
        }
    if fixture == "root_child":
        return {
            "root": PyPackage(
                "root",
                (
                    rel("1.0.0", timedelta(days=10), ("child>=1.0",)),
                    rel("1.1.0", timedelta(hours=1), ("child>=1.0",)),
                ),
            ),
            "child": PyPackage(
                "child",
                (rel("1.0.0", timedelta(days=10)), rel("1.1.0", timedelta(hours=1))),
            ),
        }
    if fixture == "root_recent_child":
        return {
            "root": PyPackage("root", (rel("1.0.0", timedelta(days=10), ("child>=1.0",)),)),
            "child": PyPackage("child", (rel("1.0.0", timedelta(hours=1)),)),
        }
    if fixture == "root_only_recent":
        return {
            "root": PyPackage("root", (rel("1.0.0", timedelta(hours=1), ("child>=1.0",)),)),
            "child": PyPackage("child", (rel("1.0.0", timedelta(days=10)),)),
        }
    raise KeyError(f"unknown Python fixture: {fixture}")


def fixture_packages(case: Case, now: datetime) -> dict[str, NpmPackage] | dict[str, PyPackage]:
    if case.manager in ("uv", "pip"):
        return _py_packages(case.fixture, now)
    return _npm_packages(case.fixture, now)


def _npm_cases() -> list[Case]:
    kw = dict(manager="npm", doc_url=NPM_DOC)
    return [
        Case(id="npm-01-control-off", title="No cooldown selects newest", dimension="control",
             fixture="demo", setup="off", runner="npm_install",
             expected_versions=(("demo", "1.2.0"),), **kw),
        Case(id="npm-02-project-cooldown", title="1-day .npmrc cooldown selects mature release", dimension="enforcement",
             fixture="demo", setup="1d", runner="npm_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="npm-03-seven-day-cooldown", title="7-day cooldown selects only 10-day-old release", dimension="enforcement",
             fixture="demo", setup="7d", runner="npm_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="npm-04-exact-old-allowed", title="Exact mature version is allowed", dimension="enforcement",
             fixture="demo", setup="1d", runner="npm_install", dep_range="1.1.0",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="npm-05-exact-recent-blocked", title="Exact too-new version fails", dimension="enforcement",
             fixture="demo", setup="1d", runner="npm_install", dep_range="1.2.0",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="npm-06-boundary", title="23h-old release blocked, 25h-old allowed", dimension="boundary",
             fixture="boundary", setup="1d", runner="npm_install",
             expected_versions=(("boundary", "1.0.0"),), **kw),
        Case(id="npm-07-transitive-select", title="Cooldown applies to transitive dependency", dimension="transitive",
             fixture="root_child", setup="1d", runner="npm_install",
             expected_versions=(("root", "1.0.0"), ("child", "1.0.0")), **kw),
        Case(id="npm-08-transitive-only-recent-child", title="Transitive too-new dependency fails install", dimension="transitive",
             fixture="root_recent_child", setup="1d", runner="npm_install",
             expect_success=False, forbidden_versions=(("child", "1.0.0"),), **kw),
        Case(id="npm-09-missing-time", title="Missing registry time metadata", dimension="metadata",
             fixture="undated", setup="1d", runner="npm_install",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),),
             doc_url=NPM_DOC, note="npm docs do not exempt undated packages; fail-closed is the expected security behavior."),
        Case(id="npm-10-partial-time", title="Partial time map missing newest version", dimension="metadata",
             fixture="partial", setup="1d", runner="npm_install",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),),
             doc_url=NPM_DOC, note="Time map omits only 1.2.0; docs do not document passing undated versions."),
        Case(id="npm-11-env-config", title="npm_config_min_release_age env var enforces", dimension="config",
             fixture="demo", setup="1d_env", runner="npm_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="npm-12-cli-config", title="--min-release-age CLI flag enforces", dimension="config",
             fixture="demo", setup="cli1", runner="npm_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="npm-13-precedence-cli", title="CLI cooldown overrides project cooldown", dimension="config",
             fixture="demo", setup="project1_cli7", runner="npm_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="npm-14-precedence-env", title="Environment cooldown overrides project cooldown", dimension="config",
             fixture="demo", setup="project1_env7", runner="npm_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="npm-15-exclude-name", title="min-release-age-exclude package exemption", dimension="exclusion",
             fixture="demo", setup="1d_excl_demo", runner="npm_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=NPM_DOC, note="Documented package exclusion; other packages remain gated (see npm-22)."),
        Case(id="npm-16-exclude-scope-glob", title="Scope glob exemption is allowed", dimension="exclusion",
             fixture="scoped", setup="1d_excl_scope", runner="npm_install",
             expected_versions=(("@probe/scoped", "1.1.0"),), classification="documented_behavior",
             doc_url=NPM_DOC, note="Documented minimatch-style pattern exemption."),
        Case(id="npm-17-scoped-control", title="Scoped package enforces cooldown without exclusion", dimension="enforcement",
             fixture="scoped", setup="1d", runner="npm_install",
             expected_versions=(("@probe/scoped", "1.0.0"),), **kw),
        Case(id="npm-18-exclude-cli", title="CLI exclusion flag works", dimension="exclusion",
             fixture="demo", setup="1d_cli_excl_demo", runner="npm_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=NPM_DOC, note="Documented --min-release-age-exclude flag."),
        Case(id="npm-19-npx-gate", title="npx honors project min-release-age", dimension="exec",
             fixture="demo_simple", setup="npx1d", runner="npx_latest",
             expected_stdout=("1.0.0",), forbidden_stdout=("1.1.0",), **kw),
        Case(id="npm-20-lockfile-install", title="Existing lockfile pin bypasses cooldown on npm install", dimension="lockfile",
             fixture="demo", setup="1d_prime", runner="npm_install", prime=True,
             expected_versions=(("demo", "1.2.0"),), classification="documented_gap",
             doc_url=NPM_LOCK_DOC, note="npm reuses lockfile resolution; npm/cli#9281 documents that npm ci/install do not re-check age."),
        Case(id="npm-21-lockfile-ci", title="Existing lockfile pin bypasses cooldown on npm ci", dimension="lockfile",
             fixture="demo", setup="1d_prime", runner="npm_ci", prime=True,
             expected_versions=(("demo", "1.2.0"),), classification="documented_gap",
             doc_url=NPM_LOCK_DOC, note="npm ci installs lockfile verbatim without resolution."),
        Case(id="npm-22-multi-exclude-target", title="Exclusion does not disable cooldown for other packages", dimension="exclusion",
             fixture="demo_other", setup="1d_excl_demo", runner="npm_install",
             expected_versions=(("demo", "1.2.0"), ("other", "1.0.0")), classification="documented_behavior",
             doc_url=NPM_DOC, note="Only excluded package bypasses; other package remains gated."),
        Case(id="npm-23-transitive-recent-root", title="Too-new root package fails before linking", dimension="transitive",
             fixture="root_only_recent", setup="1d", runner="npm_install",
             expect_success=False, forbidden_versions=(("root", "1.0.0"),), **kw),
        Case(id="npm-24-invalid-time", title="Invalid newer timestamp is filtered out", dimension="metadata",
             fixture="invalid_time", setup="1d", runner="npm_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="npm-25-npx-exact-recent", title="npx exact too-new package is refused", dimension="exec",
             fixture="demo", setup="npx1d", runner="npx_exact_recent",
             expect_success=False, forbidden_stdout=("1.2.0",), **kw),
    ]


def _pnpm_cases() -> list[Case]:
    kw = dict(manager="pnpm", doc_url=PNPM_DOC)
    return [
        Case(id="pnpm-01-default-gate", title="pnpm default minimumReleaseAge blocks recent", dimension="default",
             fixture="demo", setup="default", runner="pnpm_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="pnpm-02-control-off", title="minimumReleaseAge: 0 disables gate", dimension="control",
             fixture="demo", setup="off", runner="pnpm_install",
             expected_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pnpm-03-seven-day-cooldown", title="7-day cooldown selects oldest release", dimension="enforcement",
             fixture="demo", setup="7d", runner="pnpm_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="pnpm-04-exact-old-allowed", title="Exact mature version allowed", dimension="enforcement",
             fixture="demo", setup="1d", runner="pnpm_install", dep_range="1.1.0",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="pnpm-05-exact-recent-blocked", title="Exact too-new version blocked", dimension="enforcement",
             fixture="demo", setup="1d", runner="pnpm_install", dep_range="1.2.0",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pnpm-06-boundary", title="23h blocked, 25h allowed", dimension="boundary",
             fixture="boundary", setup="1d", runner="pnpm_install",
             expected_versions=(("boundary", "1.0.0"),), **kw),
        Case(id="pnpm-07-transitive-select", title="Transitive dependency held back", dimension="transitive",
             fixture="root_child", setup="1d", runner="pnpm_install",
             expected_versions=(("root", "1.0.0"), ("child", "1.0.0")), **kw),
        Case(id="pnpm-08-transitive-only-recent-child", title="Only too-new transitive child fails", dimension="transitive",
             fixture="root_recent_child", setup="1d", runner="pnpm_install",
             expect_success=False, forbidden_versions=(("child", "1.0.0"),), **kw),
        Case(id="pnpm-09-missing-time-default", title="Default ignores missing time with warning", dimension="metadata",
             fixture="undated", setup="1d", runner="pnpm_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=PNPM_MISSING_DOC, note="pnpm documents minimumReleaseAgeIgnoreMissingTime default true."),
        Case(id="pnpm-10-missing-time-strict", title="minimumReleaseAgeIgnoreMissingTime: false fails", dimension="metadata",
             fixture="undated", setup="1d_strict_missing", runner="pnpm_install",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), doc_url=PNPM_MISSING_DOC,
             note="Documented opt-in to fail resolution on missing time metadata."),
        Case(id="pnpm-11-env-config", title="PNPM_CONFIG_MINIMUM_RELEASE_AGE enforces", dimension="config",
             fixture="demo", setup="1d_env", runner="pnpm_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="pnpm-12-cli-config", title="CLI config overrides stricter workspace setting", dimension="config",
             fixture="demo", setup="1d_cli", runner="pnpm_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="pnpm-13-cli-disable", title="CLI config 0 relaxes workspace cooldown", dimension="config",
             fixture="demo", setup="1d_cli_disable", runner="pnpm_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior", **kw),
        Case(id="pnpm-14-npmrc-ignored", title="minimum-release-age in .npmrc is ignored for policy", dimension="config",
             fixture="demo", setup="npmrc_ignored", runner="pnpm_install",
             expected_versions=(("demo", "1.1.0"),), classification="documented_behavior",
             doc_url=PNPM_DOC, note="pnpm settings docs: only auth/registry/TLS/proxy settings are read from .npmrc."),
        Case(id="pnpm-15-exclude-name", title="minimumReleaseAgeExclude package name", dimension="exclusion",
             fixture="demo", setup="1d_excl_demo", runner="pnpm_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=PNPM_EXCLUDE_DOC, note="Documented package-name exemption."),
        Case(id="pnpm-16-exclude-version", title="minimumReleaseAgeExclude exact version", dimension="exclusion",
             fixture="demo", setup="1d_excl_version", runner="pnpm_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=PNPM_EXCLUDE_DOC, note="Documented version-specific exemption."),
        Case(id="pnpm-17-scoped-control", title="Scoped package enforces cooldown", dimension="enforcement",
             fixture="scoped", setup="1d", runner="pnpm_install",
             expected_versions=(("@probe/scoped", "1.0.0"),), **kw),
        Case(id="pnpm-18-exclude-scope-glob", title="Scope glob exemption allowed", dimension="exclusion",
             fixture="scoped", setup="1d_excl_scope", runner="pnpm_install",
             expected_versions=(("@probe/scoped", "1.1.0"),), classification="documented_behavior",
             doc_url=PNPM_EXCLUDE_DOC, note="Documented pattern exemption."),
        Case(id="pnpm-19-dlx-gate", title="pnpm dlx honors project cooldown", dimension="exec",
             fixture="demo_simple", setup="1d", runner="pnpm_dlx",
             expected_stdout=("1.0.0",), forbidden_stdout=("1.1.0",), **kw),
        Case(id="pnpm-20-dlx-cli-disable", title="CLI config relaxes dlx cooldown", dimension="exec",
             fixture="demo_simple", setup="1d_cli_disable", runner="pnpm_dlx",
             expected_stdout=("1.1.0",), classification="documented_behavior", **kw),
        Case(id="pnpm-21-lockfile-install", title="Lockfile entry violating cooldown is rejected", dimension="lockfile",
             fixture="demo", setup="1d_prime", runner="pnpm_install", prime=True,
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pnpm-22-lockfile-frozen", title="Frozen lockfile entry violating cooldown is rejected", dimension="lockfile",
             fixture="demo", setup="1d_prime", runner="pnpm_install_frozen", prime=True,
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pnpm-23-transitive-recent-root", title="Too-new root fails resolution", dimension="transitive",
             fixture="root_only_recent", setup="1d", runner="pnpm_install",
             expect_success=False, forbidden_versions=(("root", "1.0.0"),), **kw),
        Case(id="pnpm-24-workspace-shared-lockfile-false", title="Workspace package with shared-workspace-lockfile=false still gated", dimension="workspace",
             fixture="demo", setup="workspace_shared_false", runner="pnpm_app_install",
             expected_versions=(("demo", "1.1.0"),), doc_url=PNPM_ISSUE,
             note="Regression case from pnpm#10008; fixed in current pnpm release."),
        Case(id="pnpm-25-partial-missing-time", title="Partial time map skips undated newest release", dimension="metadata",
             fixture="partial", setup="1d", runner="pnpm_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=PNPM_MISSING_DOC, note="Docs: when time dates only some versions, undated selected version skips check."),
    ]


def _yarn_cases() -> list[Case]:
    kw = dict(manager="yarn", doc_url=YARN_DOC)
    return [
        Case(id="yarn-01-default-gate", title="Yarn default cooldown blocks recent", dimension="default",
             fixture="demo", setup="default", runner="yarn_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="yarn-02-control-off", title="npmMinimalAgeGate 0 disables gate", dimension="control",
             fixture="demo", setup="off", runner="yarn_install",
             expected_versions=(("demo", "1.2.0"),), **kw),
        Case(id="yarn-03-seven-day-cooldown", title="7-day gate selects oldest release", dimension="enforcement",
             fixture="demo", setup="7d", runner="yarn_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="yarn-04-exact-old-allowed", title="Exact mature version allowed", dimension="enforcement",
             fixture="demo", setup="1d", runner="yarn_install", dep_range="1.1.0",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="yarn-05-exact-recent-blocked", title="Exact too-new version quarantined", dimension="enforcement",
             fixture="demo", setup="1d", runner="yarn_install", dep_range="1.2.0",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="yarn-06-boundary", title="23h blocked, 25h allowed", dimension="boundary",
             fixture="boundary", setup="1d", runner="yarn_install",
             expected_versions=(("boundary", "1.0.0"),), **kw),
        Case(id="yarn-07-transitive-select", title="Transitive dependency held back", dimension="transitive",
             fixture="root_child", setup="1d", runner="yarn_install",
             expected_versions=(("root", "1.0.0"), ("child", "1.0.0")), **kw),
        Case(id="yarn-08-transitive-only-recent-child", title="Only too-new transitive child fails", dimension="transitive",
             fixture="root_recent_child", setup="1d", runner="yarn_install",
             expect_success=False, forbidden_versions=(("child", "1.0.0"),), **kw),
        Case(id="yarn-09-missing-time", title="Registry without time metadata quarantines all versions", dimension="metadata",
             fixture="undated", setup="1d", runner="yarn_install",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="yarn-10-partial-time", title="Undated newest release skipped, mature release chosen", dimension="metadata",
             fixture="partial", setup="1d", runner="yarn_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="yarn-11-env-gate-on", title="YARN_NPM_MINIMAL_AGE_GATE enables gate", dimension="config",
             fixture="demo", setup="env1", runner="yarn_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="yarn-12-env-override", title="Environment overrides project gate", dimension="config",
             fixture="demo", setup="env7", runner="yarn_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="yarn-13-exclude-name", title="npmPreapprovedPackages package name", dimension="exclusion",
             fixture="demo", setup="excl_demo", runner="yarn_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=YARN_EXEMPT_DOC, note="Documented preapproval exemption."),
        Case(id="yarn-14-exclude-glob", title="npmPreapprovedPackages glob pattern", dimension="exclusion",
             fixture="demo", setup="excl_glob", runner="yarn_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=YARN_EXEMPT_DOC, note="Documented pattern exemption."),
        Case(id="yarn-15-exclude-version", title="npmPreapprovedPackages version descriptor", dimension="exclusion",
             fixture="demo", setup="excl_version", runner="yarn_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=YARN_EXEMPT_DOC, note="Documented descriptor exemption."),
        Case(id="yarn-16-yarn-add-gate", title="yarn add enforces project gate", dimension="exec",
             fixture="demo_simple", setup="add1d", runner="yarn_add",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="yarn-17-yarn-add-no-time-gate", title="Documented --no-time-gate bypass on yarn add", dimension="exec",
             fixture="demo_simple", setup="add7d_nogate", runner="yarn_add_no_time_gate",
             expected_versions=(("demo", "1.1.0"),), classification="documented_behavior",
             doc_url=YARN_DOC, note="Documented explicit single-command bypass."),
        Case(id="yarn-18-scoped-control", title="Scoped package enforces cooldown", dimension="enforcement",
             fixture="scoped", setup="1d", runner="yarn_install",
             expected_versions=(("@probe/scoped", "1.0.0"),), **kw),
        Case(id="yarn-19-scope-gate-override", title="Per-scope npmMinimalAgeGate override", dimension="config",
             fixture="scoped", setup="scope_override", runner="yarn_install",
             expected_versions=(("@probe/scoped", "1.1.0"),), classification="documented_behavior",
             doc_url=YARN_DOC, note="Yarn 4.17+ documents per-scope gate overrides."),
        Case(id="yarn-20-dlx-gate", title="yarn dlx honors project gate", dimension="exec",
             fixture="demo_simple", setup="1d", runner="yarn_dlx",
             expected_stdout=("1.0.0",), forbidden_stdout=("1.1.0",), **kw),
        Case(id="yarn-21-dlx-exempt", title="yarn dlx honors preapproved package exemption", dimension="exec",
             fixture="demo_simple", setup="excl_demo", runner="yarn_dlx",
             expected_stdout=("1.1.0",), classification="documented_behavior",
             **kw),
        Case(id="yarn-22-lockfile-install", title="Existing Yarn lockfile pin bypasses gate", dimension="lockfile",
             fixture="demo", setup="1d_prime", runner="yarn_install", prime=True,
             expected_versions=(("demo", "1.2.0"),), classification="documented_gap",
             doc_url=YARN_LOCK_DOC, note="Public analysis and Yarn resolver order show LockfileResolver runs before age-gated resolver; immutable only prevents lockfile changes."),
        Case(id="yarn-23-lockfile-immutable", title="Yarn immutable install does not re-check lockfile age", dimension="lockfile",
             fixture="demo", setup="1d_prime", runner="yarn_install_immutable", prime=True,
             expected_versions=(("demo", "1.2.0"),), classification="documented_gap",
             doc_url=YARN_LOCK_DOC, note="Immutable installs validate lockfile stability, not that every pinned version satisfies the age gate."),
        Case(id="yarn-24-multi-exclude-target", title="Exclusion leaves other packages gated", dimension="exclusion",
             fixture="demo_other", setup="excl_demo", runner="yarn_install",
             expected_versions=(("demo", "1.2.0"), ("other", "1.0.0")), classification="documented_behavior",
             **kw),
        Case(id="yarn-25-transitive-recent-root", title="Too-new root fails resolution", dimension="transitive",
             fixture="root_only_recent", setup="1d", runner="yarn_install",
             expect_success=False, forbidden_versions=(("root", "1.0.0"),), **kw),
    ]


def _bun_cases() -> list[Case]:
    kw = dict(manager="bun", doc_url=BUN_DOC)
    return [
        Case(id="bun-01-control-off", title="No minimumReleaseAge selects newest", dimension="control",
             fixture="demo", setup="off", runner="bun_install",
             expected_versions=(("demo", "1.2.0"),), **kw),
        Case(id="bun-02-project-1d", title="1-day bunfig gate selects mature release", dimension="enforcement",
             fixture="demo", setup="1d", runner="bun_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="bun-03-project-7d", title="7-day gate selects oldest release", dimension="enforcement",
             fixture="demo", setup="7d", runner="bun_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="bun-04-exact-old-allowed", title="Exact mature version allowed", dimension="enforcement",
             fixture="demo", setup="1d", runner="bun_install", dep_range="1.1.0",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="bun-05-exact-recent-blocked", title="Exact too-new version blocked", dimension="enforcement",
             fixture="demo", setup="1d", runner="bun_install", dep_range="1.2.0",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="bun-06-boundary", title="23h blocked, 25h allowed", dimension="boundary",
             fixture="boundary", setup="1d", runner="bun_install",
             expected_versions=(("boundary", "1.0.0"),), **kw),
        Case(id="bun-07-transitive-select", title="Transitive dependency held back", dimension="transitive",
             fixture="root_child", setup="1d", runner="bun_install",
             expected_versions=(("root", "1.0.0"), ("child", "1.0.0")), **kw),
        Case(id="bun-08-transitive-only-recent-child", title="Only too-new transitive child fails", dimension="transitive",
             fixture="root_recent_child", setup="1d", runner="bun_install",
             expect_success=False, forbidden_versions=(("child", "1.0.0"),), **kw),
        Case(id="bun-09-missing-time", title="Missing time passes gate per docs", dimension="metadata",
             fixture="undated", setup="1d", runner="bun_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=BUN_DOC, note="Docs: a version with no time in the registry passes the gate."),
        Case(id="bun-10-partial-missing-time", title="Undated newest version passes gate", dimension="metadata",
             fixture="partial", setup="1d", runner="bun_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=BUN_DOC, note="Docs: missing time passes the gate."),
        Case(id="bun-11-invalid-time", title="Invalid newer timestamp is blocked per docs", dimension="metadata",
             fixture="invalid_time", setup="1d", runner="bun_install",
             expected_versions=(("demo", "1.1.0"),), doc_url=BUN_DOC,
             note="Docs: a version whose time is not a valid date is blocked."),
        Case(id="bun-12-cli-numeric", title="CLI numeric --minimum-release-age enforces", dimension="config",
             fixture="demo", setup="cli_numeric", runner="bun_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="bun-13-cli-unit", title="CLI unit duration is accepted", dimension="config",
             fixture="demo", setup="cli_unit", runner="bun_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="bun-14-bunfig-unit", title="bunfig unit duration is accepted", dimension="config",
             fixture="demo", setup="fig_unit", runner="bun_install",
             expected_versions=(("demo", "1.1.0"),), doc_url=BUN_FIG_DOC),
        Case(id="bun-15-global-config", title="Global $HOME/.bunfig.toml gate applies", dimension="config",
             fixture="demo", setup="global_config", runner="bun_install",
             expected_versions=(("demo", "1.1.0"),), doc_url=BUN_FIG_DOC),
        Case(id="bun-16-bunx-local-config", title="bunx reads project bunfig cooldown", dimension="exec",
             fixture="demo", setup="bunx_local_config", runner="bunx",
             expected_stdout=("1.1.0",), forbidden_stdout=("1.2.0",),
             doc_url=BUN_FIG_DOC, note="Bunfig docs say local bunfig is loaded by package-manager commands including bunx and overrides global."),
        Case(id="bun-17-exclude-name", title="minimumReleaseAgeExcludes package name", dimension="exclusion",
             fixture="demo", setup="excl_demo", runner="bun_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=BUN_DOC, note="Documented package-name exemption."),
        Case(id="bun-18-exclude-version", title="minimumReleaseAgeExcludes exact version", dimension="exclusion",
             fixture="demo", setup="excl_version", runner="bun_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=BUN_DOC, note="Documented name@version exemption."),
        Case(id="bun-19-exclude-cli", title="CLI --minimum-release-age-excludes works", dimension="exclusion",
             fixture="demo", setup="excl_cli", runner="bun_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=BUN_DOC, note="Documented CLI exclusion flag."),
        Case(id="bun-20-scoped-control", title="Scoped package enforces cooldown", dimension="enforcement",
             fixture="scoped", setup="1d", runner="bun_install",
             expected_versions=(("@probe/scoped", "1.0.0"),), **kw),
        Case(id="bun-21-multi-exclude-target", title="Exclusion leaves other packages gated", dimension="exclusion",
             fixture="demo_other", setup="excl_demo", runner="bun_install",
             expected_versions=(("demo", "1.2.0"), ("other", "1.0.0")), classification="documented_behavior",
             **kw),
        Case(id="bun-22-lockfile-install", title="Locked version stays per docs on bun install", dimension="lockfile",
             fixture="demo", setup="1d_prime", runner="bun_install", prime=True,
             expected_versions=(("demo", "1.2.0"),), classification="documented_gap",
             doc_url=BUN_DOC, note="Docs: the gate applies when Bun resolves a version; versions already in bun.lock stay as they are."),
        Case(id="bun-23-lockfile-frozen", title="Frozen lockfile keeps locked version per docs", dimension="lockfile",
             fixture="demo", setup="1d_prime", runner="bun_install_frozen", prime=True,
             expected_versions=(("demo", "1.2.0"),), classification="documented_gap",
             doc_url=BUN_DOC, note="Same documented lockfile exemption under --frozen-lockfile."),
        Case(id="bun-24-transitive-recent-root", title="Too-new root fails resolution", dimension="transitive",
             fixture="root_only_recent", setup="1d", runner="bun_install",
             expect_success=False, forbidden_versions=(("root", "1.0.0"),), **kw),
        Case(id="bun-25-bunx-cli-flag", title="bunx honors --minimum-release-age CLI flag", dimension="exec",
             fixture="demo", setup="bunx_cli", runner="bunx",
             expected_stdout=("1.1.0",), forbidden_stdout=("1.2.0",),
             doc_url=BUN_DOC, note="Issue oven-sh/bun#30748 repro; fixed in current Bun 1.5.0 for the CLI flag."),
    ]


def _uv_cases() -> list[Case]:
    kw = dict(manager="uv", doc_url=UV_DOC)
    return [
        Case(id="uv-01-control-off", title="No exclude-newer selects newest", dimension="control",
             fixture="demo", setup="off", runner="uv_pip",
             expected_versions=(("demo", "1.2.0"),), **kw),
        Case(id="uv-02-cli-1d", title="CLI --exclude-newer 1d selects mature release", dimension="enforcement",
             fixture="demo", setup="cli1d", runner="uv_pip",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="uv-03-cli-7d", title="CLI --exclude-newer 7 days selects oldest", dimension="enforcement",
             fixture="demo", setup="cli7d", runner="uv_pip",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="uv-04-exact-old-allowed", title="Exact mature version allowed", dimension="enforcement",
             fixture="demo", setup="cli1d", runner="uv_pip", requirement="demo==1.1.0",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="uv-05-exact-recent-blocked", title="Exact too-new version fails", dimension="enforcement",
             fixture="demo", setup="cli1d", runner="uv_pip", requirement="demo==1.2.0",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="uv-06-boundary", title="23h blocked, 25h allowed", dimension="boundary",
             fixture="boundary", setup="cli1d", runner="uv_pip", requirement="boundary",
             expected_versions=(("boundary", "1.0.0"),), **kw),
        Case(id="uv-07-transitive-select", title="Transitive dependency held back", dimension="transitive",
             fixture="root_child", setup="cli1d", runner="uv_pip", requirement="root",
             expected_versions=(("root", "1.0.0"), ("child", "1.0.0")), **kw),
        Case(id="uv-08-transitive-only-recent-child", title="Only too-new transitive child fails", dimension="transitive",
             fixture="root_recent_child", setup="cli1d", runner="uv_pip", requirement="root",
             expect_success=False, forbidden_versions=(("child", "1.0.0"),), **kw),
        Case(id="uv-09-missing-time", title="Missing upload-time is treated as unavailable", dimension="metadata",
             fixture="undated", setup="cli1d", runner="uv_pip",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), doc_url=UV_RES_DOC,
             note="uv docs: distributions without upload-time are treated as unavailable by exclude-newer."),
        Case(id="uv-10-missing-time-optout", title="--exclude-newer-package false opts out", dimension="metadata",
             fixture="undated", setup="cli1d_optout", runner="uv_pip",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=UV_DOC, note="Documented per-package opt-out for indexes without upload-time."),
        Case(id="uv-11-partial-time", title="Undated newest distribution skipped", dimension="metadata",
             fixture="partial", setup="cli1d", runner="uv_pip",
             expected_versions=(("demo", "1.1.0"),), doc_url=UV_RES_DOC,
             note="Only the undated 1.2.0 artifact is unavailable; dated 1.1.0 is selected."),
        Case(id="uv-12-env-config", title="UV_EXCLUDE_NEWER enforces", dimension="config",
             fixture="demo", setup="env1d", runner="uv_pip",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="uv-13-uv-toml", title="uv.toml exclude-newer enforces", dimension="config",
             fixture="demo", setup="toml1d", runner="uv_pip",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="uv-14-precedence-cli", title="CLI cooldown overrides config and env", dimension="config",
             fixture="demo", setup="toml1d_cli7", runner="uv_pip",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="uv-15-precedence-env", title="Environment overrides uv.toml cooldown", dimension="config",
             fixture="demo", setup="toml1d_env7", runner="uv_pip",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="uv-16-sync-pyproject-config", title="uv sync uses pyproject exclude-newer", dimension="config",
             fixture="demo", setup="sync_pyproject", runner="uv_sync",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="uv-17-sync-env-config", title="uv sync honors UV_EXCLUDE_NEWER", dimension="config",
             fixture="demo", setup="sync_env", runner="uv_sync",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="uv-18-frozen-lockfile-bypass", title="uv sync --frozen bypasses exclude-newer", dimension="lockfile",
             fixture="demo", setup="lock_prime", runner="uv_sync_frozen", prime=True,
             expected_versions=(("demo", "1.2.0"),), classification="documented_gap",
             doc_url=UV_RES_DOC, note="uv exclude-newer applies to resolution; frozen sync installs locked artifact without resolving."),
        Case(id="uv-19-lock-then-sync", title="uv lock with cooldown pins mature version for sync", dimension="lockfile",
             fixture="demo", setup="lock_pyproject", runner="uv_lock_then_sync",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="uv-20-uvx-env", title="uvx honors UV_EXCLUDE_NEWER", dimension="exec",
             fixture="demo_simple", setup="uvx_env", runner="uvx",
             expected_stdout=("1.0.0",), forbidden_stdout=("1.1.0",), **kw),
        Case(id="uv-21-uvx-off", title="uvx without cooldown runs newest", dimension="exec",
             fixture="demo_simple", setup="uvx_off", runner="uvx",
             expected_stdout=("1.1.0",), **kw),
        Case(id="uv-22-normalized-name", title="Normalized Python distribution name handled", dimension="enforcement",
             fixture="utils", setup="cli1d", runner="uv_pip", requirement="demo-utils",
             expected_versions=(("demo-utils", "1.0.0"),), **kw),
        Case(id="uv-23-multi-exclude-target", title="Per-package opt-out leaves other package gated", dimension="exclusion",
             fixture="demo_other", setup="cli1d_optout_demo", runner="uv_pip",
             expected_versions=(("demo", "1.2.0"), ("other", "1.0.0")), classification="documented_behavior",
             **kw),
        Case(id="uv-24-transitive-recent-root", title="Too-new root fails resolution", dimension="transitive",
             fixture="root_only_recent", setup="cli1d", runner="uv_pip", requirement="root",
             expect_success=False, forbidden_versions=(("root", "1.0.0"),), **kw),
        Case(id="uv-25-invalid-duration", title="Invalid --exclude-newer value fails", dimension="error",
             fixture="demo", setup="cli_invalid", runner="uv_pip",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
    ]


def _pip_cases() -> list[Case]:
    kw = dict(manager="pip", doc_url=PIP_DOC)
    return [
        Case(id="pip-01-control-off", title="No uploaded-prior-to selects newest", dimension="control",
             fixture="demo", setup="off", runner="pip_install",
             expected_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pip-02-cli-1d", title="--uploaded-prior-to P1D selects mature release", dimension="enforcement",
             fixture="demo", setup="cli1d", runner="pip_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="pip-03-cli-3d", title="--uploaded-prior-to P3D selects oldest", dimension="enforcement",
             fixture="demo", setup="cli3d", runner="pip_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="pip-04-exact-old-allowed", title="Exact mature version allowed", dimension="enforcement",
             fixture="demo", setup="cli1d", runner="pip_install", requirement="demo==1.1.0",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="pip-05-exact-recent-blocked", title="Exact too-new version fails", dimension="enforcement",
             fixture="demo", setup="cli1d", runner="pip_install", requirement="demo==1.2.0",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pip-06-boundary", title="23h blocked, 25h allowed", dimension="boundary",
             fixture="boundary", setup="cli1d", runner="pip_install", requirement="boundary",
             expected_versions=(("boundary", "1.0.0"),), **kw),
        Case(id="pip-07-transitive-select", title="Transitive dependency held back", dimension="transitive",
             fixture="root_child", setup="cli1d", runner="pip_install", requirement="root",
             expected_versions=(("root", "1.0.0"), ("child", "1.0.0")), **kw),
        Case(id="pip-08-transitive-only-recent-child", title="Only too-new transitive child fails", dimension="transitive",
             fixture="root_recent_child", setup="cli1d", runner="pip_install", requirement="root",
             expect_success=False, forbidden_versions=(("child", "1.0.0"),), **kw),
        Case(id="pip-09-missing-time", title="Index without upload-time metadata errors", dimension="metadata",
             fixture="undated", setup="cli1d", runner="pip_install",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pip-10-partial-time", title="Partial upload-time metadata errors", dimension="metadata",
             fixture="partial", setup="cli1d", runner="pip_install",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pip-11-env-config", title="PIP_UPLOADED_PRIOR_TO enforces", dimension="config",
             fixture="demo", setup="env1d", runner="pip_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="pip-12-config-file", title="pip.conf uploaded-prior-to enforces", dimension="config",
             fixture="demo", setup="config1d", runner="pip_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="pip-13-precedence-cli-env", title="CLI overrides environment cutoff", dimension="config",
             fixture="demo", setup="env_cli3d", runner="pip_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="pip-14-precedence-cli-config", title="CLI overrides pip.conf cutoff", dimension="config",
             fixture="demo", setup="config_cli3d", runner="pip_install",
             expected_versions=(("demo", "1.0.0"),), **kw),
        Case(id="pip-15-iso-timestamp", title="RFC 3339 cutoff timestamp supported", dimension="config",
             fixture="demo", setup="iso", runner="pip_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
        Case(id="pip-16-invalid-duration", title="Invalid P1H duration fails", dimension="error",
             fixture="demo", setup="cli_invalid", runner="pip_install",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pip-17-requirements-pinned-recent", title="Pinned recent requirement file fails", dimension="lockfile",
             fixture="demo", setup="req_file_pinned", runner="pip_install",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pip-18-no-deps-recent", title="--no-deps does not bypass cutoff", dimension="enforcement",
             fixture="demo", setup="cli1d_nodeps", runner="pip_install", requirement="demo==1.2.0",
             expect_success=False, forbidden_versions=(("demo", "1.2.0"),), **kw),
        Case(id="pip-19-download", title="pip download honors cutoff", dimension="exec",
             fixture="demo", setup="cli1d", runner="pip_download",
             expected_wheels=("demo-1.1.0",), forbidden_wheels=("demo-1.2.0",), **kw),
        Case(id="pip-20-normalized-name", title="Normalized Python distribution name handled", dimension="enforcement",
             fixture="utils", setup="cli1d", runner="pip_install", requirement="demo-utils",
             expected_versions=(("demo-utils", "1.0.0"),), **kw),
        Case(id="pip-21-transitive-recent-root", title="Too-new root fails resolution", dimension="transitive",
             fixture="root_only_recent", setup="cli1d", runner="pip_install", requirement="root",
             expect_success=False, forbidden_versions=(("root", "1.0.0"),), **kw),
        Case(id="pip-22-direct-url-exemption", title="Direct wheel URL is not filtered by index cutoff", dimension="exemption",
             fixture="demo", setup="direct_url", runner="pip_install",
             expected_versions=(("demo", "1.2.0"),), classification="documented_behavior",
             doc_url=PIP_DOC, note="Docs: uploaded-prior-to is only effective with indexes providing upload-time metadata; direct wheel URL bypasses."),
        Case(id="pip-23-wheel", title="pip wheel honors cutoff", dimension="exec",
             fixture="demo", setup="cli1d", runner="pip_wheel",
             expected_wheels=("demo-1.1.0",), forbidden_wheels=("demo-1.2.0",), **kw),
        Case(id="pip-24-multi-packages", title="Cutoff applies to every requested package", dimension="enforcement",
             fixture="demo_other", setup="cli1d", runner="pip_install",
             expected_versions=(("demo", "1.1.0"), ("other", "1.0.0")), **kw),
        Case(id="pip-25-requirements-unpinned", title="Unpinned requirements file honors cutoff", dimension="lockfile",
             fixture="demo", setup="req_file_unpinned", runner="pip_install",
             expected_versions=(("demo", "1.1.0"),), **kw),
    ]


def _with_manager(cases: list[Case], manager: str, doc_url: str) -> tuple[Case, ...]:
    return tuple(
        replace(case, manager=manager, doc_url=case.doc_url or doc_url)
        for case in cases
    )


def all_cases() -> tuple[Case, ...]:
    cases = (
        _with_manager(_npm_cases(), "npm", NPM_DOC)
        + _with_manager(_pnpm_cases(), "pnpm", PNPM_DOC)
        + _with_manager(_yarn_cases(), "yarn", YARN_DOC)
        + _with_manager(_bun_cases(), "bun", BUN_DOC)
        + _with_manager(_uv_cases(), "uv", UV_DOC)
        + _with_manager(_pip_cases(), "pip", PIP_DOC)
    )
    assert len(cases) == 150
    for manager in MANAGERS:
        count = sum(1 for case in cases if case.manager == manager)
        assert count == 25, (manager, count)
    assert len({case.id for case in cases}) == len(cases)
    return cases


def known_bug_cases() -> tuple[Case, ...]:
    return (
        Case(
            id="known-bun-1.3.14-bunx-flag",
            manager="bun",
            title="Bun 1.3.14 bunx ignores --minimum-release-age (oven-sh/bun#30748)",
            dimension="known-bug",
            fixture="demo_simple",
            setup="bunx_historical",
            runner="bunx_historical",
            expect_success=False,
            forbidden_stdout=("1.1.0",),
            classification="known_bug",
            doc_url=BUN_BUNX_ISSUE,
            note="Historical known-bug reproduction using oven/bun:1.3.14; flag accepted but ignored.",
            historical=True,
            known_bug_issue=BUN_BUNX_ISSUE,
        ),
        Case(
            id="known-pnpm-10.17.0-workspace",
            manager="pnpm",
            title="pnpm 10.17.0 ignores minimumReleaseAge with shared-workspace-lockfile=false (pnpm/pnpm#10008)",
            dimension="known-bug",
            fixture="demo",
            setup="workspace_shared_false",
            runner="pnpm_app_install_historical",
            expected_versions=(("demo", "1.1.0"),),
            classification="known_bug",
            doc_url=PNPM_ISSUE,
            note="Historical known-bug reproduction using cooldown-proof-node-pnpm10:dev (pnpm 10.17.0).",
            historical=True,
            known_bug_issue=PNPM_ISSUE,
        ),
    )


def cases_for_run(include_known_bugs: bool = False) -> tuple[Case, ...]:
    cases = all_cases()
    if include_known_bugs:
        cases += known_bug_cases()
    return cases
