#!/usr/bin/env python3
"""Recompute the cooldown-proof gate from checked-in evidence rows."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_MANAGERS = ("npm", "pnpm", "yarn", "bun", "uv", "pip")
EVIDENCE_FILES = (
    "reports/matrix.json",
    "reports/known-bugs.json",
    "reports/matrix.csv",
    "reports/known-bugs.csv",
)
MATRIX_PATH = "reports/matrix.json"
KNOWN_BUGS_PATH = "reports/known-bugs.json"

MIN_TOTAL_CASES = 150
MIN_CASES_PER_MANAGER = 25
MIN_VIOLATION_BEHAVIORS = 2
MIN_VIOLATION_MANAGERS = 2
MIN_KNOWN_BUGS = 2

ROW_REQUIRED_FIELDS = (
    "case_id",
    "manager",
    "dimension",
    "status",
    "classification",
    "expected",
    "actual",
    "detail",
    "historical",
)
KNOWN_REQUIRED_FIELDS = ROW_REQUIRED_FIELDS + ("doc_url",)


def sha256_file(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _load_json(root: Path, relpath: str, issues: list[str]) -> dict[str, Any] | None:
    path = root / relpath
    if not path.is_file():
        issues.append(f"missing evidence file: {relpath}")
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        issues.append(f"cannot parse {relpath}: {exc}")
        return None
    if not isinstance(payload, dict):
        issues.append(f"{relpath}: top-level JSON must be an object")
        return None
    return payload


def _validate_rows(
    payload: dict[str, Any] | None,
    relpath: str,
    issues: list[str],
    *,
    historical: bool,
) -> tuple[list[dict[str, Any]], str]:
    if payload is None:
        return [], "missing"
    run = payload.get("run")
    run_status = run.get("status") if isinstance(run, dict) else None
    if not isinstance(run, dict):
        issues.append(f"{relpath}: missing run object")
    elif run_status != "completed":
        issues.append(f"{relpath}: run status is {run_status!r}, expected 'completed'")
    results = payload.get("results")
    if not isinstance(results, list):
        issues.append(f"{relpath}: missing results list")
        return [], run_status if isinstance(run_status, str) else "invalid"

    required = KNOWN_REQUIRED_FIELDS if historical else ROW_REQUIRED_FIELDS
    rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, row in enumerate(results):
        if not isinstance(row, dict):
            issues.append(f"{relpath}: result[{index}] is not an object")
            continue
        missing = [field for field in required if field not in row]
        if missing:
            issues.append(f"{relpath}: result[{index}] missing fields: {', '.join(missing)}")
            continue
        case_id = row.get("case_id")
        manager = row.get("manager")
        dimension = row.get("dimension")
        status = row.get("status")
        classification = row.get("classification")
        if not isinstance(case_id, str) or not case_id:
            issues.append(f"{relpath}: result[{index}] has invalid case_id")
            continue
        if case_id in seen_ids:
            issues.append(f"{relpath}: duplicate case_id {case_id}")
        seen_ids.add(case_id)
        if not isinstance(manager, str) or not manager:
            issues.append(f"{relpath}: {case_id} has invalid manager")
            continue
        if not isinstance(dimension, str) or not dimension:
            issues.append(f"{relpath}: {case_id} has invalid dimension")
            continue
        if not isinstance(status, str) or not isinstance(classification, str):
            issues.append(f"{relpath}: {case_id} has invalid status/classification")
            continue
        if row.get("historical") is not historical:
            issues.append(f"{relpath}: {case_id} historical is {row.get('historical')!r}")
        actual = row.get("actual")
        if not isinstance(row.get("expected"), dict) or not isinstance(actual, dict):
            issues.append(f"{relpath}: {case_id} expected/actual must be objects")
        elif actual.get("error"):
            issues.append(f"{relpath}: {case_id} has harness error: {actual['error']}")
        if not isinstance(row.get("detail"), str) or not row["detail"]:
            issues.append(f"{relpath}: {case_id} missing detail")
        if status == "error" or classification == "error":
            issues.append(f"{relpath}: {case_id} has harness error status")

        if historical:
            if (status, classification) not in {("known_bug", "known_bug"), ("matched", "known_bug")}:
                issues.append(
                    f"{relpath}: {case_id} invalid status/classification {status!r}/{classification!r}"
                )
            doc_url = row.get("doc_url")
            if not isinstance(doc_url, str) or not doc_url.startswith("https://"):
                issues.append(f"{relpath}: {case_id} missing https doc_url")
        else:
            if status not in {"matched", "violation"}:
                issues.append(f"{relpath}: {case_id} invalid status {status!r}")
            if classification not in {"conformant", "documented_behavior", "documented_gap", "violation"}:
                issues.append(f"{relpath}: {case_id} invalid classification {classification!r}")
            if (status == "violation") != (classification == "violation"):
                issues.append(f"{relpath}: {case_id} violation status/classification mismatch")
        rows.append(row)
    return rows, run_status if isinstance(run_status, str) else "invalid"


def _summary_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_status = Counter(row["status"] for row in rows)
    by_classification = Counter(row["classification"] for row in rows)
    by_manager: dict[str, Any] = {}
    for manager in sorted({row["manager"] for row in rows}):
        subset = [row for row in rows if row["manager"] == manager]
        by_manager[manager] = {
            "total": len(subset),
            "by_status": dict(sorted(Counter(row["status"] for row in subset).items())),
            "by_classification": dict(sorted(Counter(row["classification"] for row in subset).items())),
        }
    return {
        "total": len(rows),
        "by_status": dict(sorted(by_status.items())),
        "by_classification": dict(sorted(by_classification.items())),
        "by_manager": by_manager,
    }


def _check_summary(
    payload: dict[str, Any] | None,
    rows: list[dict[str, Any]],
    relpath: str,
    issues: list[str],
) -> None:
    if payload is None:
        return
    summary = payload.get("summary")
    if not isinstance(summary, dict):
        issues.append(f"{relpath}: missing summary object")
        return
    expected = _summary_counts(rows)
    if summary.get("total") != expected["total"]:
        issues.append(
            f"{relpath}: summary total {summary.get('total')!r} != row count {expected['total']}"
        )
    for key in ("by_status", "by_classification"):
        if summary.get(key) != expected[key]:
            issues.append(f"{relpath}: summary {key} disagrees with rows")
    by_manager = summary.get("by_manager")
    if not isinstance(by_manager, dict):
        issues.append(f"{relpath}: missing summary.by_manager object")
        return
    for manager, counts in expected["by_manager"].items():
        actual = by_manager.get(manager)
        if not isinstance(actual, dict):
            issues.append(f"{relpath}: summary.by_manager missing {manager}")
            continue
        for key in ("total", "by_status", "by_classification"):
            if actual.get(key) != counts[key]:
                issues.append(f"{relpath}: summary.by_manager[{manager}].{key} disagrees with rows")
    for extra in sorted(set(by_manager) - set(expected["by_manager"])):
        issues.append(f"{relpath}: summary.by_manager has extra manager {extra}")


def _assemble(
    evidence_hashes: dict[str, str | None],
    matrix_rows: list[dict[str, Any]],
    matrix_run_status: str,
    known_rows: list[dict[str, Any]],
    known_run_status: str,
    integrity_issues: list[str],
) -> dict[str, Any]:
    total_cases = len(matrix_rows)
    error_count = sum(
        1
        for row in matrix_rows
        if row.get("status") == "error" or row.get("classification") == "error"
    )
    by_manager = Counter(row["manager"] for row in matrix_rows)
    per_manager = {manager: by_manager.get(manager, 0) for manager in REQUIRED_MANAGERS}
    min_cases_per_manager = min(per_manager.values()) if per_manager else 0
    statuses = dict(sorted(Counter(row["status"] for row in matrix_rows).items()))
    classifications = dict(sorted(Counter(row["classification"] for row in matrix_rows).items()))

    violation_rows = [
        row
        for row in matrix_rows
        if row.get("status") == "violation" and row.get("classification") == "violation"
    ]
    behavior_keys = sorted(
        {f"{row['manager']}:{row['dimension']}" for row in violation_rows}
    )
    violation_managers = sorted({row["manager"] for row in violation_rows})
    violation_case_ids = sorted(row["case_id"] for row in violation_rows)

    known_bug_rows = [
        row
        for row in known_rows
        if row.get("status") == "known_bug" and row.get("classification") == "known_bug"
    ]
    known_issue_urls = sorted(
        {
            row["doc_url"]
            for row in known_bug_rows
            if isinstance(row.get("doc_url"), str) and row["doc_url"]
        }
    )
    known_case_ids = sorted(row["case_id"] for row in known_bug_rows)
    known_managers = sorted({row["manager"] for row in known_bug_rows})

    matrix_complete = matrix_run_status == "completed" and error_count == 0
    criteria = [
        {
            "id": "standard_cases",
            "description": "Completed standard-release matrix cases with zero harness errors.",
            "threshold": MIN_TOTAL_CASES,
            "observed": total_cases,
            "passed": total_cases >= MIN_TOTAL_CASES and matrix_complete,
            "details": {
                "run_status": matrix_run_status,
                "cases_by_status": statuses,
                "cases_by_classification": classifications,
                "error_rows": error_count,
            },
        },
        {
            "id": "manager_coverage",
            "description": "Minimum cases per required manager (npm, pnpm, yarn, bun, uv, pip) in the completed matrix.",
            "threshold": MIN_CASES_PER_MANAGER,
            "observed": min_cases_per_manager,
            "passed": min_cases_per_manager >= MIN_CASES_PER_MANAGER and matrix_complete,
            "details": {
                "required_managers": list(REQUIRED_MANAGERS),
                "cases_per_manager": per_manager,
            },
        },
        {
            "id": "undocumented_violation_behaviors",
            "description": (
                "Distinct undocumented current violation behaviors from matrix violation rows "
                "grouped by manager+dimension; must span at least two managers and two cases."
            ),
            "threshold": MIN_VIOLATION_BEHAVIORS,
            "observed": len(behavior_keys),
            "passed": (
                len(behavior_keys) >= MIN_VIOLATION_BEHAVIORS
                and len(violation_managers) >= MIN_VIOLATION_MANAGERS
                and len(violation_rows) >= MIN_VIOLATION_BEHAVIORS
                and matrix_complete
            ),
            "details": {
                "behavior_keys": behavior_keys,
                "managers": violation_managers,
                "managers_count": len(violation_managers),
                "case_ids": violation_case_ids,
                "case_count": len(violation_rows),
            },
        },
        {
            "id": "historical_known_bugs_reproduced",
            "description": (
                "Distinct historical known-bug reproductions in the separate known-bugs profile "
                "with known_bug status/classification and historical flag."
            ),
            "threshold": MIN_KNOWN_BUGS,
            "observed": len(known_issue_urls),
            "passed": (
                len(known_issue_urls) >= MIN_KNOWN_BUGS
                and len(known_bug_rows) >= MIN_KNOWN_BUGS
                and known_run_status == "completed"
            ),
            "details": {
                "case_ids": known_case_ids,
                "issue_urls": known_issue_urls,
                "managers": known_managers,
                "reproduced_rows": len(known_bug_rows),
            },
        },
    ]

    kills = [
        {
            "id": "evidence_integrity",
            "description": (
                "Required evidence is missing/unparseable, a run is not completed, a row has a "
                "harness error or malformed state, or a recorded summary disagrees with its rows."
            ),
            "observed": len(integrity_issues),
            "triggered": bool(integrity_issues),
            "details": list(integrity_issues),
        },
        {
            "id": "matrix_case_shortfall",
            "description": (
                f"Fewer than {MIN_TOTAL_CASES} standard cases or fewer than "
                f"{MIN_CASES_PER_MANAGER} cases for any required manager."
            ),
            "observed": total_cases,
            "triggered": total_cases < MIN_TOTAL_CASES
            or min_cases_per_manager < MIN_CASES_PER_MANAGER,
            "details": {
                "total": total_cases,
                "min_cases_per_manager": min_cases_per_manager,
                "cases_per_manager": per_manager,
            },
        },
        {
            "id": "violation_shortfall",
            "description": (
                f"Fewer than {MIN_VIOLATION_BEHAVIORS} distinct undocumented violation behaviors "
                f"across at least {MIN_VIOLATION_MANAGERS} managers/cases."
            ),
            "observed": len(behavior_keys),
            "triggered": (
                len(behavior_keys) < MIN_VIOLATION_BEHAVIORS
                or len(violation_managers) < MIN_VIOLATION_MANAGERS
                or len(violation_rows) < MIN_VIOLATION_BEHAVIORS
            ),
            "details": {
                "behavior_keys": behavior_keys,
                "managers": violation_managers,
                "case_ids": violation_case_ids,
            },
        },
        {
            "id": "known_bug_shortfall",
            "description": f"Fewer than {MIN_KNOWN_BUGS} distinct historical known-bug reproductions.",
            "observed": len(known_issue_urls),
            "triggered": len(known_issue_urls) < MIN_KNOWN_BUGS
            or len(known_bug_rows) < MIN_KNOWN_BUGS,
            "details": {"issue_urls": known_issue_urls, "case_ids": known_case_ids},
        },
    ]

    all_success_passed = all(item["passed"] for item in criteria)
    kill_triggered = any(item["triggered"] for item in kills)
    gate_passed = bool(all_success_passed and not kill_triggered)
    flags = {
        "all_success_passed": all_success_passed,
        "kill_triggered": kill_triggered,
        "gate_passed": gate_passed,
        "fail_closed": True,
    }
    return {
        "schema_version": 1,
        "project": "cooldown-proof",
        "gate_protocol": "retro-local-gate-v1",
        "excluded_external_clauses": ["maintainer confirmation", "upstream adoption"],
        "evidence_hashes": evidence_hashes,
        "evidence": {
            "matrix": {
                "path": MATRIX_PATH,
                "sha256": evidence_hashes.get(MATRIX_PATH),
                "run_status": matrix_run_status,
                "rows": len(matrix_rows),
            },
            "known_bugs": {
                "path": KNOWN_BUGS_PATH,
                "sha256": evidence_hashes.get(KNOWN_BUGS_PATH),
                "run_status": known_run_status,
                "rows": len(known_rows),
            },
        },
        "criteria": criteria,
        "kills": kills,
        "flags": flags,
        "all_success_passed": all_success_passed,
        "kill_triggered": kill_triggered,
        "gate_passed": gate_passed,
        "fail_closed": True,
    }


def _compute_gate(root: Path) -> dict[str, Any]:
    integrity_issues: list[str] = []
    evidence_hashes = {rel: sha256_file(root / rel) for rel in EVIDENCE_FILES}
    for rel, digest in evidence_hashes.items():
        if digest is None and rel not in {MATRIX_PATH, KNOWN_BUGS_PATH}:
            integrity_issues.append(f"missing evidence file: {rel}")

    matrix_payload = _load_json(root, MATRIX_PATH, integrity_issues)
    known_payload = _load_json(root, KNOWN_BUGS_PATH, integrity_issues)
    matrix_rows, matrix_run_status = _validate_rows(
        matrix_payload, MATRIX_PATH, integrity_issues, historical=False
    )
    known_rows, known_run_status = _validate_rows(
        known_payload, KNOWN_BUGS_PATH, integrity_issues, historical=True
    )
    _check_summary(matrix_payload, matrix_rows, MATRIX_PATH, integrity_issues)
    _check_summary(known_payload, known_rows, KNOWN_BUGS_PATH, integrity_issues)
    return _assemble(
        evidence_hashes,
        matrix_rows,
        matrix_run_status,
        known_rows,
        known_run_status,
        integrity_issues,
    )


def compute_gate(root: Path | str = REPO_ROOT) -> dict[str, Any]:
    root = Path(root)
    try:
        return _compute_gate(root)
    except Exception as exc:  # defensive: never fail open on malformed evidence
        evidence_hashes = {rel: sha256_file(root / rel) for rel in EVIDENCE_FILES}
        return _assemble(
            evidence_hashes,
            [],
            "error",
            [],
            "error",
            [f"unexpected gate evaluation error: {type(exc).__name__}: {exc}"],
        )


def serialize_gate(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="repository root containing reports/")
    parser.add_argument("--out", type=Path, default=None, help="output gate JSON (default: <root>/reports/gate.json)")
    parser.add_argument("--check", action="store_true", help="check the checked-in gate JSON is fresh and passing")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    out = args.out.resolve() if args.out is not None else root / "reports" / "gate.json"
    payload = compute_gate(root)
    text = serialize_gate(payload)

    if args.check:
        fresh = False
        try:
            fresh = out.is_file() and json.loads(out.read_text(encoding="utf-8")) == payload
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            fresh = False
        if not payload["gate_passed"]:
            fresh = False
        if not args.quiet:
            state = "FRESH" if fresh else "STALE_OR_FAILED"
            print(f"gate check: {state}; gate_passed={payload['gate_passed']} out={out}")
        return 0 if fresh else 1

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    if not args.quiet:
        failed = [item["id"] for item in payload["criteria"] if not item["passed"]]
        triggered = [item["id"] for item in payload["kills"] if item["triggered"]]
        print(
            f"gate_passed={payload['gate_passed']} "
            f"all_success_passed={payload['all_success_passed']} "
            f"kill_triggered={payload['kill_triggered']} "
            f"failed_criteria={failed} triggered_kills={triggered} -> {out}"
        )
    return 0 if payload["gate_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
