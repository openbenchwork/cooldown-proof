from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from . import scenarios
from .harness import Store


def _case_index() -> dict[str, scenarios.Case]:
    return {case.id: case for case in scenarios.cases_for_run(include_known_bugs=True)}


def _short_expected(expected: dict[str, Any]) -> str:
    parts: list[str] = []
    if not expected.get("success", True):
        parts.append("fail")
    if expected.get("versions"):
        parts.extend(f"{name}=={version}" for name, version in expected["versions"].items())
    if expected.get("stdout"):
        parts.append("stdout=" + ",".join(expected["stdout"]))
    if expected.get("wheels"):
        parts.append("wheel=" + ",".join(expected["wheels"]))
    return "; ".join(parts) if parts else "success"


def _short_actual(actual: dict[str, Any]) -> str:
    if actual.get("error"):
        return f"error: {actual['error']}"
    versions = actual.get("versions") or {}
    parts: list[str] = []
    if "returncode" in actual:
        parts.append(f"rc={actual['returncode']}")
    if versions:
        parts.extend(f"{name}=={','.join(values)}" for name, values in versions.items())
    if actual.get("wheels"):
        parts.append("wheels=" + ",".join(actual["wheels"]))
    stdout = (actual.get("stdout_excerpt") or "").strip().replace("\n", " / ")
    if stdout and not versions and not actual.get("wheels"):
        parts.append("stdout=" + stdout[-120:])
    return "; ".join(parts)


def summarize(results: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows = list(results)
    by_status = Counter(row["status"] for row in rows)
    by_classification = Counter(row["classification"] for row in rows)
    by_manager: dict[str, dict[str, Any]] = {}
    managers = sorted({row["manager"] for row in rows})
    for manager in managers:
        subset = [row for row in rows if row["manager"] == manager]
        by_manager[manager] = {
            "total": len(subset),
            "by_status": dict(sorted(Counter(row["status"] for row in subset).items())),
            "by_classification": dict(sorted(Counter(row["classification"] for row in subset).items())),
            "versions": sorted({row["manager_version"] for row in subset}),
        }
    index = _case_index()
    by_dimension = Counter()
    for row in rows:
        case = index.get(row["case_id"])
        by_dimension[case.dimension if case else "unknown"] += 1
    return {
        "total": len(rows),
        "by_status": dict(sorted(by_status.items())),
        "by_classification": dict(sorted(by_classification.items())),
        "by_manager": by_manager,
        "by_dimension": dict(sorted(by_dimension.items())),
    }


def export_run(
    store: Store,
    run_id: int,
    *,
    json_path: Path | str | None = None,
    csv_path: Path | str | None = None,
    md_path: Path | str | None = None,
) -> dict[str, Any]:
    run = store.get_run(run_id)
    if run is None:
        raise KeyError(f"run {run_id} not found")
    metadata = json.loads(run["metadata_json"])
    raw_results = store.get_results(run_id)
    index = _case_index()
    results: list[dict[str, Any]] = []
    for row in raw_results:
        case = index.get(row["case_id"])
        expected = row["expected_json"] or {}
        actual = row["actual_json"] or {}
        results.append(
            {
                "case_id": row["case_id"],
                "manager": row["manager"],
                "manager_version": row["manager_version"],
                "title": case.title if case else row["case_id"],
                "dimension": case.dimension if case else "unknown",
                "status": row["status"],
                "classification": row["classification"],
                "matched": bool(row["matched"]),
                "expected": expected,
                "actual": actual,
                "detail": row["detail"],
                "returncode": row["returncode"],
                "command": row["command_json"],
                "stdout": row["stdout"],
                "stderr": row["stderr"],
                "installed": row["installed_json"],
                "wheels": row["wheels_json"],
                "duration_s": row["duration_s"],
                "timestamp": row["timestamp"],
                "error": row["error"],
                "doc_url": row["doc_url"],
                "note": row["note"],
                "historical": bool(row["historical"]),
            }
        )
    summary = summarize(results)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "run": {
            "id": run["id"],
            "started_at": run["started_at"],
            "finished_at": run["finished_at"],
            "status": run["status"],
            "metadata": metadata,
        },
        "summary": summary,
        "results": results,
    }
    if json_path is not None:
        path = Path(json_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n")
    if csv_path is not None:
        path = Path(csv_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "case_id",
                    "manager",
                    "manager_version",
                    "title",
                    "dimension",
                    "status",
                    "classification",
                    "matched",
                    "expected",
                    "actual",
                    "detail",
                    "returncode",
                    "duration_s",
                    "timestamp",
                    "doc_url",
                    "note",
                    "historical",
                    "command",
                    "stdout_excerpt",
                    "stderr_excerpt",
                ]
            )
            for item in results:
                writer.writerow(
                    [
                        item["case_id"],
                        item["manager"],
                        item["manager_version"],
                        item["title"],
                        item["dimension"],
                        item["status"],
                        item["classification"],
                        item["matched"],
                        json.dumps(item["expected"], sort_keys=True),
                        json.dumps(item["actual"], sort_keys=True),
                        item["detail"],
                        item["returncode"],
                        item["duration_s"],
                        item["timestamp"],
                        item["doc_url"],
                        item["note"],
                        item["historical"],
                        " ".join(item["command"] or []),
                        (item["stdout"] or "")[-2000:],
                        (item["stderr"] or "")[-2000:],
                    ]
                )
    if md_path is not None:
        path = Path(md_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_markdown(payload, index), encoding="utf-8")
    return payload


def _markdown(payload: dict[str, Any], index: dict[str, scenarios.Case]) -> str:
    run = payload["run"]
    summary = payload["summary"]
    lines = [
        "# cooldown-proof matrix",
        "",
        f"Generated: {payload['generated_at']}  ",
        f"Run: {run['id']}  ",
        f"Status: {run['status']}  ",
        f"Total cases: {summary['total']}",
        "",
        "## Summary",
        "",
        "Status: " + ", ".join(f"`{key}`={value}" for key, value in summary["by_status"].items()),
        "",
        "Classification: "
        + ", ".join(f"`{key}`={value}" for key, value in summary["by_classification"].items()),
        "",
        "| Manager | Version | Total | Matched | Violation | Known bug | Error |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for manager, stats in summary["by_manager"].items():
        status = stats["by_status"]
        versions = ", ".join(stats["versions"])
        lines.append(
            f"| {manager} | {versions} | {stats['total']} | {status.get('matched', 0)} | "
            f"{status.get('violation', 0)} | {status.get('known_bug', 0)} | {status.get('error', 0)} |"
        )
    interesting = [
        item
        for item in payload["results"]
        if item["status"] != "matched" or item["classification"] != "conformant"
    ]
    lines.extend(["", "## Findings and exemptions", ""])
    if not interesting:
        lines.append("All cases matched conformant expectations.")
    else:
        lines.extend(
            [
                "| Case | Manager | Dimension | Status | Classification | Expected | Actual | Detail | Source |",
                "|---|---|---|---|---|---|---|---|---|",
            ]
        )
        for item in interesting:
            source = item["doc_url"] or ""
            if item["case_id"] in index:
                note = item["note"] or ""
                if note:
                    source = f"{source} — {note}" if source else note
            lines.append(
                "| {case} | {manager} | {dim} | {status} | {classification} | {expected} | {actual} | {detail} | {source} |".format(
                    case=item["case_id"],
                    manager=item["manager"],
                    dim=item["dimension"],
                    status=item["status"],
                    classification=item["classification"],
                    expected=_short_expected(item["expected"]).replace("|", "\\|"),
                    actual=_short_actual(item["actual"]).replace("|", "\\|"),
                    detail=(item["detail"] or "").replace("|", "\\|"),
                    source=source.replace("|", "\\|"),
                )
            )
    lines.extend(
        [
            "",
            "## Full matrix",
            "",
            "| Case | Manager | Dimension | Status | Classification | Expected | Actual |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for item in payload["results"]:
        lines.append(
            "| {case} | {manager} | {dim} | {status} | {classification} | {expected} | {actual} |".format(
                case=item["case_id"],
                manager=item["manager"],
                dim=item["dimension"],
                status=item["status"],
                classification=item["classification"],
                expected=_short_expected(item["expected"]).replace("|", "\\|"),
                actual=_short_actual(item["actual"]).replace("|", "\\|"),
            )
        )
    lines.append("")
    return "\n".join(lines)


def print_summary(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    run = payload["run"]
    print(f"run {run['id']} ({run['status']}), {summary['total']} cases")
    print("  status: " + ", ".join(f"{key}={value}" for key, value in summary["by_status"].items()))
    print(
        "  classification: "
        + ", ".join(f"{key}={value}" for key, value in summary["by_classification"].items())
    )
    for manager, stats in summary["by_manager"].items():
        print(
            f"  {manager} ({', '.join(stats['versions'])}): "
            + ", ".join(f"{key}={value}" for key, value in stats["by_status"].items())
        )
