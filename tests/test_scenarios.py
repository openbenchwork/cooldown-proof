import urllib.request
from datetime import datetime, timezone

from cooldown_proof import scenarios


def test_matrix_has_25_cases_per_manager():
    cases = scenarios.all_cases()
    assert len(cases) == 150
    for manager in scenarios.MANAGERS:
        manager_cases = [case for case in cases if case.manager == manager]
        assert len(manager_cases) == 25, manager
        assert all(case.id.startswith(f"{manager}-") for case in manager_cases)


def test_case_ids_are_unique_and_have_assertions():
    cases = scenarios.all_cases()
    assert len({case.id for case in cases}) == 150
    for case in cases:
        assert case.doc_url.startswith("https://")
        if case.expect_success:
            assert case.expected_versions or case.expected_stdout or case.expected_wheels, case.id
        else:
            assert (
                case.forbidden_versions
                or case.forbidden_stdout
                or case.forbidden_wheels
                or case.known_bug_issue
            ), case.id
        assert case.classification in {
            "conformant",
            "documented_behavior",
            "documented_gap",
            "known_bug",
        }


def test_documented_gaps_are_explicit():
    gaps = [case.id for case in scenarios.all_cases() if case.classification == "documented_gap"]
    assert gaps == [
        "npm-20-lockfile-install",
        "npm-21-lockfile-ci",
        "yarn-22-lockfile-install",
        "yarn-23-lockfile-immutable",
        "bun-22-lockfile-install",
        "bun-23-lockfile-frozen",
        "uv-18-frozen-lockfile-bypass",
    ]


def test_known_bug_cases_are_separate_from_matrix():
    known = scenarios.known_bug_cases()
    assert len(known) == 2
    assert all(case.historical and case.classification == "known_bug" for case in known)
    assert {case.manager for case in known} == {"bun", "pnpm"}
    assert not set(case.id for case in known) & {case.id for case in scenarios.all_cases()}


def test_known_bug_case_versions_and_issues():
    bun_case, pnpm_case = scenarios.known_bug_cases()
    assert "30748" in bun_case.known_bug_issue
    assert "10008" in pnpm_case.known_bug_issue


def test_npm_fixtures_cover_metadata_and_transitive_cases():
    now = datetime.now(timezone.utc)
    assert set(scenarios._npm_packages("demo", now)) == {"demo"}
    assert set(scenarios._npm_packages("root_child", now)) == {"root", "child"}
    assert set(scenarios._npm_packages("root_recent_child", now)) == {"root", "child"}
    assert set(scenarios._npm_packages("root_only_recent", now)) == {"root", "child"}
    assert set(scenarios._npm_packages("scoped", now)) == {"@probe/scoped"}
    assert set(scenarios._npm_packages("demo_other", now)) == {"demo", "other"}
    assert scenarios._npm_packages("undated", now)["demo"].include_time is False
    assert scenarios._npm_packages("partial", now)["demo"].missing_time_versions == frozenset({"1.2.0"})
    invalid = scenarios._npm_packages("invalid_time", now)["demo"]
    assert dict(invalid.time_overrides) == {"1.2.0": "not-a-date"}


def test_py_fixtures_cover_normalization_and_transitive_cases():
    now = datetime.now(timezone.utc)
    assert set(scenarios._py_packages("demo", now)) == {"demo"}
    assert set(scenarios._py_packages("utils", now)) == {"demo-utils"}
    assert set(scenarios._py_packages("root_child", now)) == {"root", "child"}
    assert scenarios._py_packages("undated", now)["demo"].include_time is False
    assert scenarios._py_packages("partial", now)["demo"].missing_time_versions == frozenset({"1.2.0"})


def test_scoped_and_missing_time_registry_payloads():
    from cooldown_proof.registry import NpmRegistry
    from cooldown_proof.scenarios import Case

    now = datetime.now(timezone.utc)
    case = Case(
        id="test",
        title="test",
        dimension="test",
        fixture="invalid_time",
        setup="1d",
        runner="npm_install",
        manager="npm",
    )
    packages = scenarios.fixture_packages(case, now)
    with NpmRegistry(packages, quiet=True) as registry:
        with urllib.request.urlopen(f"{registry.url}/demo") as response:
            import json

            data = json.loads(response.read())
    assert data["time"]["1.2.0"] == "not-a-date"
    assert data["versions"]["1.2.0"]["bin"] == {"demo": "cli.js"}


def test_each_manager_has_required_dimensions():
    cases = scenarios.all_cases()
    for manager in scenarios.MANAGERS:
        dimensions = {case.dimension for case in cases if case.manager == manager}
        assert {"control", "enforcement", "config", "transitive", "metadata", "boundary"} <= dimensions
