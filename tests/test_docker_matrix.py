import json

import pytest

from cooldown_proof.harness import run_matrix
from cooldown_proof.runners import docker_available

pytestmark = [
    pytest.mark.docker,
    pytest.mark.skipif(not docker_available(), reason="docker not available"),
]

SMOKE_CASES = [
    "npm-02-project-cooldown",
    "npm-19-npx-gate",
    "npm-20-lockfile-install",
    "pnpm-07-transitive-select",
    "pnpm-21-lockfile-install",
    "pnpm-24-workspace-shared-lockfile-false",
    "yarn-16-yarn-add-gate",
    "yarn-22-lockfile-install",
    "bun-25-bunx-cli-flag",
    "bun-16-bunx-local-config",
    "uv-16-sync-pyproject-config",
    "uv-20-uvx-env",
    "pip-12-config-file",
    "pip-22-direct-url-exemption",
]


def test_matrix_smoke_all_managers(tmp_path):
    db = tmp_path / "smoke.sqlite"
    run_id, results = run_matrix(db, case_ids=SMOKE_CASES)
    assert run_id == 1
    assert len(results) == len(SMOKE_CASES)
    assert all(row["status"] != "error" for row in results)
    expect_violation = {"bun-16-bunx-local-config"}
    for row in results:
        if row["case_id"] in expect_violation:
            assert row["status"] == "violation"
        else:
            assert row["status"] == "matched", row["case_id"]


def test_known_bug_regressions_reproduce(tmp_path):
    db = tmp_path / "known.sqlite"
    known_ids = ["known-bun-1.3.14-bunx-flag", "known-pnpm-10.17.0-workspace"]
    _, results = run_matrix(db, include_known_bugs=True, case_ids=known_ids)
    assert {row["case_id"] for row in results} == set(known_ids)
    assert all(row["status"] == "known_bug" for row in results)


def test_cli_run_writes_reports(tmp_path):
    from cooldown_proof.cli import main

    db = tmp_path / "cli.sqlite"
    json_path = tmp_path / "r.json"
    csv_path = tmp_path / "r.csv"
    md_path = tmp_path / "r.md"
    rc = main(
        [
            "run",
            "--db",
            str(db),
            "--case",
            "npm-02-project-cooldown",
            "--json-out",
            str(json_path),
            "--csv-out",
            str(csv_path),
            "--md-out",
            str(md_path),
            "--quiet",
        ]
    )
    assert rc == 0
    payload = json.loads(json_path.read_text())
    assert payload["summary"]["total"] == 1
    assert payload["results"][0]["status"] == "matched"
    assert csv_path.exists() and "npm-02-project-cooldown" in csv_path.read_text()
    assert "# cooldown-proof matrix" in md_path.read_text()
    assert db.exists()
