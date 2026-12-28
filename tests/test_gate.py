import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GATE_SCRIPT = ROOT / "experiments" / "check_gate.py"


def _load_gate_module():
    spec = importlib.util.spec_from_file_location("check_gate", GATE_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = _load_gate_module()


def _copy_reports(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    shutil.copytree(ROOT / "reports", root / "reports")
    return root


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _refresh_summary(payload: dict) -> None:
    rows = payload["results"]
    payload["summary"]["total"] = len(rows)
    payload["summary"]["by_status"] = dict(sorted(Counter(row["status"] for row in rows).items()))
    payload["summary"]["by_classification"] = dict(
        sorted(Counter(row["classification"] for row in rows).items())
    )
    by_manager = {}
    for manager in sorted({row["manager"] for row in rows}):
        subset = [row for row in rows if row["manager"] == manager]
        by_manager[manager] = {
            "total": len(subset),
            "by_status": dict(sorted(Counter(row["status"] for row in subset).items())),
            "by_classification": dict(sorted(Counter(row["classification"] for row in subset).items())),
            "versions": sorted({row["manager_version"] for row in subset}),
        }
    payload["summary"]["by_manager"] = by_manager


def _criteria(payload: dict) -> dict:
    return {item["id"]: item for item in payload["criteria"]}


def _kills(payload: dict) -> dict:
    return {item["id"]: item for item in payload["kills"]}


def test_checked_in_gate_passes_and_is_fresh():
    payload = gate.compute_gate(ROOT)
    assert payload["all_success_passed"] is True
    assert payload["kill_triggered"] is False
    assert payload["gate_passed"] is True
    assert payload["fail_closed"] is True
    assert payload["flags"] == {
        "all_success_passed": True,
        "kill_triggered": False,
        "gate_passed": True,
        "fail_closed": True,
    }
    criteria = _criteria(payload)
    assert criteria["standard_cases"]["observed"] == 150
    assert criteria["standard_cases"]["passed"] is True
    assert criteria["manager_coverage"]["observed"] == 25
    assert criteria["manager_coverage"]["passed"] is True
    violations = criteria["undocumented_violation_behaviors"]
    assert violations["observed"] == 2
    assert violations["passed"] is True
    assert violations["details"]["managers"] == ["bun", "npm"]
    assert violations["details"]["case_count"] == 3
    known = criteria["historical_known_bugs_reproduced"]
    assert known["observed"] == 2
    assert known["passed"] is True
    assert all(item["passed"] for item in payload["criteria"])
    assert all(not item["triggered"] for item in payload["kills"])
    assert _load_json(ROOT / "reports" / "gate.json") == payload


def test_evidence_hashes_match_checked_in_files():
    payload = gate.compute_gate(ROOT)
    expected = {
        rel: hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() for rel in gate.EVIDENCE_FILES
    }
    assert payload["evidence_hashes"] == expected
    assert payload["evidence"]["matrix"]["sha256"] == expected["reports/matrix.json"]
    assert payload["evidence"]["known_bugs"]["sha256"] == expected["reports/known-bugs.json"]


def test_gate_recomputes_violations_and_fails_below_threshold(tmp_path):
    root = _copy_reports(tmp_path)
    matrix_path = root / "reports" / "matrix.json"
    matrix = _load_json(matrix_path)
    for row in matrix["results"]:
        if row["case_id"] in {"npm-09-missing-time", "npm-10-partial-time"}:
            row["status"] = "matched"
            row["classification"] = "conformant"
            row["matched"] = True
    _refresh_summary(matrix)
    _write_json(matrix_path, matrix)

    payload = gate.compute_gate(root)
    criteria = _criteria(payload)
    assert criteria["undocumented_violation_behaviors"]["observed"] == 1
    assert criteria["undocumented_violation_behaviors"]["details"]["case_count"] == 1
    assert criteria["undocumented_violation_behaviors"]["passed"] is False
    assert criteria["standard_cases"]["passed"] is True
    assert criteria["historical_known_bugs_reproduced"]["passed"] is True
    assert payload["gate_passed"] is False
    assert payload["kill_triggered"] is True
    assert _kills(payload)["violation_shortfall"]["triggered"] is True


def test_gate_recomputes_known_bugs_and_fails_below_threshold(tmp_path):
    root = _copy_reports(tmp_path)
    known_path = root / "reports" / "known-bugs.json"
    known = _load_json(known_path)
    known["results"] = known["results"][:1]
    _refresh_summary(known)
    _write_json(known_path, known)

    payload = gate.compute_gate(root)
    criteria = _criteria(payload)
    assert criteria["historical_known_bugs_reproduced"]["observed"] == 1
    assert criteria["historical_known_bugs_reproduced"]["passed"] is False
    assert criteria["undocumented_violation_behaviors"]["passed"] is True
    assert payload["gate_passed"] is False
    assert payload["kill_triggered"] is True
    assert _kills(payload)["known_bug_shortfall"]["triggered"] is True


def test_gate_recomputes_case_count_and_manager_coverage(tmp_path):
    root = _copy_reports(tmp_path)
    matrix_path = root / "reports" / "matrix.json"
    matrix = _load_json(matrix_path)
    matrix["results"] = [
        row for row in matrix["results"] if row["case_id"] != "npm-01-control-off"
    ]
    _refresh_summary(matrix)
    _write_json(matrix_path, matrix)

    payload = gate.compute_gate(root)
    criteria = _criteria(payload)
    assert criteria["standard_cases"]["observed"] == 149
    assert criteria["standard_cases"]["passed"] is False
    assert criteria["manager_coverage"]["observed"] == 24
    assert criteria["manager_coverage"]["passed"] is False
    assert payload["gate_passed"] is False
    assert _kills(payload)["matrix_case_shortfall"]["triggered"] is True


@pytest.mark.parametrize("mode", ["missing", "corrupt"])
def test_gate_fails_closed_on_missing_or_corrupt_evidence(tmp_path, mode):
    root = tmp_path / "repo"
    if mode == "corrupt":
        shutil.copytree(ROOT / "reports", root / "reports")
        (root / "reports" / "matrix.json").write_text("{not valid json", encoding="utf-8")

    payload = gate.compute_gate(root)
    assert payload["gate_passed"] is False
    assert payload["kill_triggered"] is True
    assert payload["fail_closed"] is True
    criteria = _criteria(payload)
    if mode == "missing":
        assert payload["all_success_passed"] is False
        assert all(not item["passed"] for item in payload["criteria"])
    else:
        assert criteria["standard_cases"]["passed"] is False
        assert criteria["manager_coverage"]["passed"] is False
        assert criteria["undocumented_violation_behaviors"]["passed"] is False
    integrity = _kills(payload)["evidence_integrity"]
    assert integrity["triggered"] is True
    assert integrity["observed"] >= 1


def test_cli_check_freshness_and_write_mode(tmp_path):
    fresh = subprocess.run(
        [sys.executable, str(GATE_SCRIPT), "--check", "--quiet"],
        cwd=tmp_path,
        check=False,
    )
    assert fresh.returncode == 0

    root = _copy_reports(tmp_path)
    out = root / "reports" / "gate.json"
    copied = subprocess.run(
        [sys.executable, str(GATE_SCRIPT), "--root", str(root), "--check", "--quiet"],
        cwd=tmp_path,
        check=False,
    )
    assert copied.returncode == 0

    matrix_path = root / "reports" / "matrix.json"
    matrix = _load_json(matrix_path)
    matrix["results"].pop()
    _refresh_summary(matrix)
    _write_json(matrix_path, matrix)

    stale = subprocess.run(
        [sys.executable, str(GATE_SCRIPT), "--root", str(root), "--check", "--quiet"],
        cwd=tmp_path,
        check=False,
    )
    assert stale.returncode != 0

    write = subprocess.run(
        [sys.executable, str(GATE_SCRIPT), "--root", str(root), "--quiet"],
        cwd=tmp_path,
        check=False,
    )
    assert write.returncode != 0
    written = _load_json(out)
    assert written["gate_passed"] is False
    assert _kills(written)["matrix_case_shortfall"]["triggered"] is True
