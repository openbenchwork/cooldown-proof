import json

from cooldown_proof import harness, reporting, scenarios
from cooldown_proof.harness import CaseRun, Store, evaluate_case, run_matrix


def _case(case_id: str = "npm-01-control-off", **overrides):
    base = next(case for case in scenarios.all_cases() if case.id == case_id)
    return scenarios.Case(**{**base.__dict__, **overrides})


def _run(case, *, returncode=0, installed=None, wheels=None, stdout="", stderr="", error=None):
    return CaseRun(
        case=case,
        manager_version="test",
        command=("test",),
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
        installed=installed or {},
        wheels=wheels or [],
        duration_s=0.01,
        timestamp="2026-01-01T00:00:00Z",
        error=error,
    )


def test_evaluate_success_and_classification():
    case = _case()
    evaluation = evaluate_case(case, _run(case, installed={"demo": ["1.2.0"]}))
    assert evaluation["matched"] is True
    assert evaluation["status"] == "matched"
    assert evaluation["classification"] == "conformant"


def test_evaluate_documented_gap_matches_expected_behavior():
    case = _case("npm-20-lockfile-install")
    evaluation = evaluate_case(case, _run(case, installed={"demo": ["1.2.0"]}))
    assert evaluation["matched"] is True
    assert evaluation["classification"] == "documented_gap"


def test_evaluate_violation_when_expected_failure_succeeds():
    case = _case("npm-05-exact-recent-blocked")
    evaluation = evaluate_case(case, _run(case, installed={"demo": ["1.2.0"]}))
    assert evaluation["matched"] is False
    assert evaluation["status"] == "violation"


def test_evaluate_forbidden_version_fails_even_on_nonzero_exit():
    case = _case("pnpm-23-transitive-recent-root")
    evaluation = evaluate_case(case, _run(case, returncode=1, installed={"root": ["1.0.0"]}))
    assert evaluation["matched"] is False
    assert evaluation["status"] == "violation"


def test_evaluate_known_bug_reproduction():
    bun_case = scenarios.known_bug_cases()[0]
    evaluation = evaluate_case(bun_case, _run(bun_case, stdout="1.1.0\n"))
    assert evaluation["matched"] is False
    assert evaluation["status"] == "known_bug"
    assert evaluation["classification"] == "known_bug"


def test_evaluate_exec_stdout():
    case = _case("bun-25-bunx-cli-flag")
    good = evaluate_case(case, _run(case, stdout="1.1.0\n"))
    bad = evaluate_case(case, _run(case, stdout="1.2.0\n"))
    assert good["matched"] is True
    assert bad["matched"] is False


def test_evaluate_runner_error():
    case = _case()
    evaluation = evaluate_case(case, _run(case, error="docker failed"))
    assert evaluation["status"] == "error"
    assert evaluation["classification"] == "error"


def _manifest(path, name, version):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"name": name, "version": version}))


def test_inspect_js_npm_nested_layout(tmp_path):
    _manifest(tmp_path / "node_modules" / "root" / "package.json", "root", "1.0.0")
    _manifest(tmp_path / "node_modules" / "root" / "node_modules" / "child" / "package.json", "child", "1.0.0")
    found = harness._inspect_js(tmp_path, ["root", "child"], "npm")
    assert found == {"child": ["1.0.0"], "root": ["1.0.0"]}


def test_inspect_js_pnpm_ignores_unlinked_virtual_store(tmp_path):
    _manifest(tmp_path / "node_modules" / ".pnpm" / "root@1.0.0" / "node_modules" / "root" / "package.json", "root", "1.0.0")
    _manifest(tmp_path / "node_modules" / ".pnpm" / "root@1.0.0" / "node_modules" / "child" / "package.json", "child", "1.0.0")
    found = harness._inspect_js(tmp_path, ["root", "child"], "pnpm")
    assert found == {}


def test_inspect_js_pnpm_traverses_linked_virtual_store(tmp_path):
    root_link = tmp_path / "node_modules" / "root"
    root_link.parent.mkdir(parents=True)
    root_link.symlink_to(".pnpm/root@1.0.0/node_modules/root")
    _manifest(tmp_path / "node_modules" / ".pnpm" / "root@1.0.0" / "node_modules" / "root" / "package.json", "root", "1.0.0")
    _manifest(tmp_path / "node_modules" / ".pnpm" / "root@1.0.0" / "node_modules" / "child" / "package.json", "child", "1.0.0")
    found = harness._inspect_js(tmp_path, ["root", "child"], "pnpm")
    assert found == {"child": ["1.0.0"], "root": ["1.0.0"]}


def test_inspect_py_and_wheels(tmp_path):
    meta = tmp_path / ".venv" / "lib" / "python3.12" / "site-packages" / "demo_utils-1.0.0.dist-info" / "METADATA"
    meta.parent.mkdir(parents=True)
    meta.write_text("Metadata-Version: 2.1\nName: demo-utils\nVersion: 1.0.0\n")
    cache = tmp_path / ".uv-cache" / "demo-9.9.9.dist-info" / "METADATA"
    cache.parent.mkdir(parents=True)
    cache.write_text("Name: demo\nVersion: 9.9.9\n")
    wheel = tmp_path / "wheels" / "demo-1.1.0-py3-none-any.whl"
    wheel.parent.mkdir()
    wheel.write_bytes(b"")
    assert harness._inspect_py(tmp_path) == {"demo-utils": ["1.0.0"]}
    assert harness._inspect_wheels(tmp_path) == ["demo-1.1.0-py3-none-any.whl"]


def test_sqlite_store_transactional_and_resumable(tmp_path):
    db = tmp_path / "results.sqlite"
    store = Store(db)
    run_id = store.create_run(["a", "b"], {"versions": {"npm": "test"}})
    case = _case()
    evaluation = evaluate_case(case, _run(case, installed={"demo": ["1.2.0"]}))
    evaluation.update(
        {
            "manager_version": "test",
            "returncode": 0,
            "command": ("test",),
            "stdout": "",
            "stderr": "",
            "duration_s": 0.1,
            "timestamp": "2026-01-01T00:00:00Z",
        }
    )
    store.add_result(run_id, case, evaluation)
    assert store.completed_case_ids(run_id) == {case.id}
    store.finish_run(run_id, "interrupted")
    store.close()

    reopened = Store(db)
    assert reopened.latest_resumable(["a", "b"]) == run_id
    reopened.finish_run(run_id, "completed")
    assert reopened.latest_resumable(["a", "b"]) is None
    assert reopened.get_results(run_id)[0]["case_id"] == case.id
    reopened.close()


def test_run_matrix_resume_executes_only_missing_cases(monkeypatch, tmp_path):
    monkeypatch.setattr(harness, "collect_versions", lambda: {m: "test" for m in scenarios.MANAGERS})
    cases = scenarios.all_cases()
    by_id = {case.id: case for case in cases}
    selected = ["npm-01-control-off", "npm-02-project-cooldown"]
    calls: list[str] = []

    def fake_execute(case, timeout=180):
        del timeout
        calls.append(case.id)
        version = case.expected_versions[0][1]
        return _run(case, installed={"demo": [version]})

    monkeypatch.setattr(harness, "execute_case", fake_execute)
    db_path = tmp_path / "resume.sqlite"
    store = Store(db_path)
    run_id = store.create_run(selected, {"versions": {m: "test" for m in scenarios.MANAGERS}})
    case = by_id[selected[0]]
    evaluation = evaluate_case(case, _run(case, installed={"demo": ["1.2.0"]}))
    evaluation.update(
        {
            "manager_version": "test",
            "returncode": 0,
            "command": ("test",),
            "stdout": "",
            "stderr": "",
            "duration_s": 0.1,
            "timestamp": "2026-01-01T00:00:00Z",
        }
    )
    store.add_result(run_id, case, evaluation)
    store.finish_run(run_id, "interrupted")
    store.close()

    resumed_id, results = run_matrix(db_path, resume=True, case_ids=selected, progress=None)
    assert resumed_id == run_id
    assert calls == ["npm-02-project-cooldown"]
    assert {row["case_id"] for row in results} == set(selected)


def test_report_export_json_csv_md(tmp_path):
    store = Store(tmp_path / "r.sqlite")
    run_id = store.create_run(["npm-01-control-off"], {"versions": {"npm": "test"}})
    case = _case()
    evaluation = evaluate_case(case, _run(case, installed={"demo": ["1.2.0"]}))
    evaluation.update(
        {
            "manager_version": "test",
            "returncode": 0,
            "command": ("test",),
            "stdout": "",
            "stderr": "",
            "duration_s": 0.1,
            "timestamp": "2026-01-01T00:00:00Z",
        }
    )
    store.add_result(run_id, case, evaluation)
    store.finish_run(run_id, "completed")
    payload = reporting.export_run(
        store,
        run_id,
        json_path=tmp_path / "out.json",
        csv_path=tmp_path / "out.csv",
        md_path=tmp_path / "out.md",
    )
    store.close()
    assert payload["summary"]["total"] == 1
    assert json.loads((tmp_path / "out.json").read_text())["results"][0]["case_id"] == "npm-01-control-off"
    assert "case_id,manager" in (tmp_path / "out.csv").read_text()
    assert "# cooldown-proof matrix" in (tmp_path / "out.md").read_text()
