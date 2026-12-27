from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from . import scenarios
from .pypi_registry import PyPIRegistry
from .registry import NpmRegistry
from .runners import (
    BUN_IMAGE,
    BUN_REPRO_IMAGE,
    NODE_IMAGE,
    PNPM10_IMAGE,
    PYTHON_IMAGE,
    CommandResult,
    docker_available,
    run_bun,
    run_bunx,
    run_docker,
    run_npm,
    run_npm_command,
    run_npx,
    run_pip_command,
    run_pip_install,
    run_pnpm,
    run_pnpm_command,
    run_uv_pip_install,
    run_uv_project,
    run_uvx,
    run_yarn,
    run_yarn_command,
)


def _canonical_py(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _work_root() -> str | None:
    explicit = os.environ.get("COOLDOWN_PROOF_TMPDIR")
    if explicit:
        Path(explicit).mkdir(parents=True, exist_ok=True)
        return explicit
    default = Path("/tmp/opencode")
    if default.is_dir() and os.access(default, os.W_OK):
        return str(default)
    return None


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def _remove(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink(missing_ok=True)
    elif path.exists():
        shutil.rmtree(path, ignore_errors=True)


def _fixture_deps(case: scenarios.Case) -> dict[str, str]:
    if case.runner in ("yarn_add", "yarn_add_no_time_gate"):
        return {}
    spec = case.dep_range or "^1.0.0"
    if case.fixture in ("demo", "demo_simple", "undated", "partial", "invalid_time"):
        return {"demo": spec}
    if case.fixture == "boundary":
        return {"boundary": spec}
    if case.fixture == "scoped":
        return {"@probe/scoped": spec}
    if case.fixture in ("root_child", "root_recent_child", "root_only_recent"):
        return {"root": spec}
    if case.fixture == "utils":
        return {"demo-utils": spec}
    if case.fixture == "demo_other":
        return {"demo": spec, "other": spec}
    raise KeyError(f"no JS dependency mapping for fixture {case.fixture}")


def _write_js_manifest(case: scenarios.Case, workdir: Path) -> None:
    data: dict[str, Any] = {
        "name": "probe",
        "version": "1.0.0",
        "dependencies": _fixture_deps(case),
    }
    if case.manager == "yarn":
        data["packageManager"] = "yarn@4.19.0"
    _write(workdir / "package.json", json.dumps(data, sort_keys=True) + "\n")


def _default_py_requirements(case: scenarios.Case) -> tuple[str, ...]:
    if case.requirement:
        return (case.requirement,)
    if case.fixture in ("demo", "demo_simple", "undated", "partial"):
        return ("demo",)
    if case.fixture == "boundary":
        return ("boundary",)
    if case.fixture in ("root_child", "root_recent_child", "root_only_recent"):
        return ("root",)
    if case.fixture == "utils":
        return ("demo-utils",)
    if case.fixture == "demo_other":
        return ("demo", "other")
    raise KeyError(f"no Python requirement mapping for fixture {case.fixture}")


# ---------------------------------------------------------------------------
# Project preparation


def _prepare_npm(case: scenarios.Case, workdir: Path, url: str, phase: str) -> None:
    gate: str | None = None
    exclude: list[str] = []
    if phase == "test":
        if case.setup in ("1d", "1d_prime", "project1_cli7", "project1_env7", "npx1d"):
            gate = "1"
        elif case.setup == "7d":
            gate = "7"
        elif case.setup in ("1d_excl_demo", "1d_cli_excl_demo"):
            gate = "1"
            exclude = ["demo"]
        elif case.setup == "1d_excl_scope":
            gate = "1"
            exclude = ["@probe/*"]
        elif case.setup in ("off", "1d_env", "cli1"):
            pass
        else:
            raise KeyError(f"unknown npm setup: {case.setup}")
    lines = [f"registry={url}"]
    if gate is not None:
        lines.append(f"min-release-age={gate}")
    for pattern in exclude:
        lines.append(f"min-release-age-exclude[]={pattern}")
    _write(workdir / ".npmrc", "\n".join(lines) + "\n")
    _write_js_manifest(case, workdir)


def _prepare_pnpm(case: scenarios.Case, workdir: Path, url: str, phase: str) -> None:
    if case.setup == "workspace_shared_false":
        _write(workdir / "package.json", json.dumps({"name": "root", "private": True, "version": "1.0.0"}) + "\n")
        _write(workdir / ".npmrc", f"registry={url}\n")
        _write(
            workdir / "pnpm-workspace.yaml",
            "packages:\n  - packages/app\nminimumReleaseAge: 1440\n",
        )
        app = workdir / "packages" / "app"
        _write(
            app / "package.json",
            json.dumps({"name": "app", "version": "1.0.0", "dependencies": {"demo": "^1.0.0"}}) + "\n",
        )
        _write(
            app / ".npmrc",
            f"registry={url}\nshared-workspace-lockfile = false\n",
        )
        return

    npmrc = f"registry={url}\n"
    if case.setup == "npmrc_ignored":
        npmrc += "minimum-release-age=0\n"
    _write(workdir / ".npmrc", npmrc)
    _write_js_manifest(case, workdir)

    yaml: str | None = None
    if phase == "prime":
        yaml = "minimumReleaseAge: 0\n"
    elif case.setup == "default":
        yaml = None
    elif case.setup == "off":
        yaml = "minimumReleaseAge: 0\n"
    elif case.setup == "7d":
        yaml = "minimumReleaseAge: 10080\n"
    elif case.setup in ("1d", "1d_prime", "1d_cli_disable"):
        yaml = "minimumReleaseAge: 1440\n"
    elif case.setup == "1d_strict_missing":
        yaml = "minimumReleaseAge: 1440\nminimumReleaseAgeIgnoreMissingTime: false\n"
    elif case.setup == "1d_env":
        yaml = "minimumReleaseAge: 0\n"
    elif case.setup == "1d_cli":
        yaml = "minimumReleaseAge: 10080\n"
    elif case.setup == "1d_excl_demo":
        yaml = "minimumReleaseAge: 1440\nminimumReleaseAgeExclude:\n  - demo\n"
    elif case.setup == "1d_excl_version":
        yaml = "minimumReleaseAge: 1440\nminimumReleaseAgeExclude:\n  - 'demo@1.2.0'\n"
    elif case.setup == "1d_excl_scope":
        yaml = "minimumReleaseAge: 1440\nminimumReleaseAgeExclude:\n  - '@probe/*'\n"
    elif case.setup == "npmrc_ignored":
        yaml = None
    else:
        raise KeyError(f"unknown pnpm setup: {case.setup}")
    workspace = workdir / "pnpm-workspace.yaml"
    if yaml is None:
        workspace.unlink(missing_ok=True)
    else:
        _write(workspace, yaml)


def _prepare_yarn(case: scenarios.Case, workdir: Path, url: str, phase: str) -> None:
    gate: str | None = None
    extra: list[str] = []
    if phase == "prime":
        gate = "0"
    elif case.setup == "default":
        gate = None
    elif case.setup == "off":
        gate = "0"
    elif case.setup in ("1d", "1d_prime"):
        gate = "1d"
    elif case.setup == "7d":
        gate = "7d"
    elif case.setup == "env1":
        gate = "0"
    elif case.setup == "env7":
        gate = "1d"
    elif case.setup == "excl_demo":
        gate = "1d"
        extra = ["npmPreapprovedPackages:", "  - demo"]
    elif case.setup == "excl_glob":
        gate = "1d"
        extra = ["npmPreapprovedPackages:", '  - "demo*"']
    elif case.setup == "excl_version":
        gate = "1d"
        extra = ["npmPreapprovedPackages:", '  - "demo@1.2.0"']
    elif case.setup in ("add1d", "add7d_nogate"):
        gate = "1d" if case.setup == "add1d" else "7d"
    elif case.setup == "scope_override":
        gate = "1d"
        extra = [
            "npmScopes:",
            "  probe:",
            f'    npmRegistryServer: "{url}"',
            '    npmMinimalAgeGate: "0"',
        ]
    else:
        raise KeyError(f"unknown Yarn setup: {case.setup}")
    lines = [
        "nodeLinker: node-modules",
        f'npmRegistryServer: "{url}"',
        "unsafeHttpWhitelist:",
        '  - "127.0.0.1"',
        "enableGlobalCache: false",
    ]
    if gate is not None:
        lines.append(f'npmMinimalAgeGate: "{gate}"')
    lines.extend(extra)
    _write(workdir / ".yarnrc.yml", "\n".join(lines) + "\n")
    _write_js_manifest(case, workdir)


def _prepare_bun(case: scenarios.Case, workdir: Path, url: str, phase: str) -> None:
    lines = ["[install]", f'registry = "{url}"']
    home_config = False
    if phase == "prime" or case.setup in (
        "off",
        "cli_numeric",
        "cli_unit",
        "excl_cli",
        "bunx_cli",
        "bunx_historical",
    ):
        lines.append("minimumReleaseAge = 0")
    elif case.setup in ("1d", "1d_prime"):
        lines.append("minimumReleaseAge = 86400")
    elif case.setup == "7d":
        lines.append("minimumReleaseAge = 604800")
    elif case.setup == "fig_unit":
        lines.append('minimumReleaseAge = "1d"')
    elif case.setup == "global_config":
        home_config = True
    elif case.setup == "excl_demo":
        lines.append("minimumReleaseAge = 86400")
        lines.append('minimumReleaseAgeExcludes = ["demo"]')
    elif case.setup == "excl_version":
        lines.append("minimumReleaseAge = 86400")
        lines.append('minimumReleaseAgeExcludes = ["demo@1.2.0"]')
    elif case.setup == "bunx_local_config":
        lines.append("minimumReleaseAge = 86400")
    else:
        raise KeyError(f"unknown Bun setup: {case.setup}")
    _write(workdir / "bunfig.toml", "\n".join(lines) + "\n")
    if home_config:
        _write(
            workdir / ".home" / ".bunfig.toml",
            f'[install]\nregistry = "{url}"\nminimumReleaseAge = 86400\n',
        )
    _write_js_manifest(case, workdir)


def _uv_pyproject(include_exclude_newer: bool = False) -> str:
    lines = [
        "[project]",
        'name = "probe"',
        'version = "0.0.0"',
        'requires-python = ">=3.12"',
        'dependencies = ["demo"]',
        "",
        "[tool.uv]",
        "package = false",
    ]
    if include_exclude_newer:
        lines.append('exclude-newer = "1d"')
    return "\n".join(lines) + "\n"


def _prepare_uv(case: scenarios.Case, workdir: Path, url: str, phase: str) -> None:
    del url
    if case.setup in ("toml1d", "toml1d_cli7", "toml1d_env7"):
        _write(workdir / "uv.toml", 'exclude-newer = "1d"\n')
    if case.runner in ("uv_sync", "uv_sync_frozen", "uv_lock_then_sync") or case.setup in (
        "sync_pyproject",
        "sync_env",
        "lock_prime",
        "lock_pyproject",
    ):
        _write(
            workdir / "pyproject.toml",
            _uv_pyproject(include_exclude_newer=case.setup == "sync_pyproject"),
        )
    # Prime and test phases intentionally share the same project files; the
    # lockfile written during prime must survive into the test phase.


def _prepare_pip(case: scenarios.Case, workdir: Path, url: str, phase: str) -> None:
    del url, phase
    if case.setup in ("config1d", "config_cli3d"):
        _write(workdir / "pip.conf", "[global]\nuploaded-prior-to = P1D\n")
    if case.setup == "req_file_pinned":
        _write(workdir / "requirements.txt", "demo==1.2.0\n")
    elif case.setup == "req_file_unpinned":
        _write(workdir / "requirements.txt", "demo\n")


def prepare_case(case: scenarios.Case, workdir: Path, url: str, phase: str) -> None:
    if case.manager == "npm":
        _prepare_npm(case, workdir, url, phase)
    elif case.manager == "pnpm":
        _prepare_pnpm(case, workdir, url, phase)
    elif case.manager == "yarn":
        _prepare_yarn(case, workdir, url, phase)
    elif case.manager == "bun":
        _prepare_bun(case, workdir, url, phase)
    elif case.manager == "uv":
        _prepare_uv(case, workdir, url, phase)
    elif case.manager == "pip":
        _prepare_pip(case, workdir, url, phase)
    else:
        raise KeyError(case.manager)


# ---------------------------------------------------------------------------
# Invocation


def _invoke(case: scenarios.Case, workdir: Path, url: str, now: datetime, phase: str) -> CommandResult:
    if phase == "prime":
        if case.manager == "npm":
            return run_npm(workdir)
        if case.manager == "pnpm":
            return run_pnpm(workdir)
        if case.manager == "yarn":
            return run_yarn(workdir)
        if case.manager == "bun":
            return run_bun(workdir)
        if case.manager == "uv":
            return run_uv_project(workdir, ["lock", "--index-url", url])
        raise KeyError(f"no prime runner for {case.manager}")

    extra: list[str] = []
    env: dict[str, str] = {}

    if case.manager == "npm":
        if case.setup == "1d_env":
            env["npm_config_min_release_age"] = "1"
        elif case.setup == "cli1":
            extra = ["--min-release-age=1"]
        elif case.setup == "project1_cli7":
            extra = ["--min-release-age=7"]
        elif case.setup == "project1_env7":
            env["npm_config_min_release_age"] = "7"
        elif case.setup == "1d_cli_excl_demo":
            extra = ["--min-release-age-exclude=demo"]
        if case.runner == "npm_install":
            return run_npm(workdir, extra_args=extra, env=env)
        if case.runner == "npm_ci":
            return run_npm_command(
                workdir,
                ["ci", "--ignore-scripts", "--no-audit", "--no-fund", *extra],
                env=env,
            )
        if case.runner == "npx_latest":
            return run_npx(workdir, ["--yes", "--package=demo@latest", "demo"], env=env)
        if case.runner == "npx_exact_recent":
            return run_npx(workdir, ["--yes", "--package=demo@1.2.0", "demo"], env=env)
        raise KeyError(case.runner)

    if case.manager == "pnpm":
        if case.setup == "1d_env":
            env["PNPM_CONFIG_MINIMUM_RELEASE_AGE"] = "1440"
        elif case.setup == "1d_cli":
            extra = ["--config.minimum-release-age=1440"]
        elif case.setup == "1d_cli_disable":
            extra = ["--config.minimum-release-age=0"]
        if case.runner == "pnpm_install":
            return run_pnpm(workdir, extra_args=extra, env=env)
        if case.runner == "pnpm_install_frozen":
            return run_pnpm(workdir, extra_args=["--frozen-lockfile", *extra], env=env)
        if case.runner == "pnpm_dlx":
            return run_pnpm_command(workdir, [*extra, "dlx", "demo@latest"], env=env)
        if case.runner == "pnpm_app_install":
            return run_pnpm_command(workdir / "packages" / "app", ["install", "--ignore-scripts"], env=env)
        if case.runner == "pnpm_app_install_historical":
            return run_pnpm_command(
                workdir / "packages" / "app",
                ["install", "--ignore-scripts"],
                env=env,
                image=PNPM10_IMAGE,
            )
        raise KeyError(case.runner)

    if case.manager == "yarn":
        if case.setup == "env1":
            env["YARN_NPM_MINIMAL_AGE_GATE"] = "1d"
        elif case.setup == "env7":
            env["YARN_NPM_MINIMAL_AGE_GATE"] = "7d"
        if case.runner == "yarn_install":
            return run_yarn(workdir, extra_args=extra, env=env)
        if case.runner == "yarn_install_immutable":
            return run_yarn(workdir, extra_args=["--immutable", *extra], env=env)
        if case.runner == "yarn_add":
            return run_yarn_command(workdir, ["add", "demo", "--mode=skip-build"], env=env)
        if case.runner == "yarn_add_no_time_gate":
            return run_yarn_command(
                workdir,
                ["add", "demo", "--mode=skip-build", "--no-time-gate"],
                env=env,
            )
        if case.runner == "yarn_dlx":
            return run_yarn_command(workdir, ["dlx", "demo@latest"], env=env)
        raise KeyError(case.runner)

    if case.manager == "bun":
        if case.setup == "cli_numeric":
            extra = ["--minimum-release-age=86400"]
        elif case.setup == "cli_unit":
            extra = ["--minimum-release-age=1d"]
        elif case.setup == "excl_cli":
            extra = ["--minimum-release-age-excludes", "demo"]
        elif case.setup == "global_config":
            env["HOME"] = "/work/.home"
        if case.runner == "bun_install":
            return run_bun(workdir, extra_args=extra, env=env)
        if case.runner == "bun_install_frozen":
            return run_bun(workdir, extra_args=["--frozen-lockfile", *extra], env=env)
        if case.runner == "bunx":
            bunx_env = {"BUN_CONFIG_REGISTRY": url}
            if case.setup == "bunx_cli":
                return run_bunx(
                    workdir,
                    ["--minimum-release-age=86400", "demo@latest"],
                    env=bunx_env,
                )
            if case.setup == "bunx_local_config":
                return run_bunx(workdir, ["demo@latest"], env=bunx_env)
            raise KeyError(f"unknown bunx setup: {case.setup}")
        if case.runner == "bunx_historical":
            return run_bunx(
                workdir,
                ["--minimum-release-age=3155760000", "demo@latest"],
                env={"BUN_CONFIG_REGISTRY": url},
                image=BUN_REPRO_IMAGE,
            )
        raise KeyError(case.runner)

    if case.manager == "uv":
        if case.setup == "cli1d":
            extra = ["--exclude-newer", "1d"]
        elif case.setup == "cli7d":
            extra = ["--exclude-newer", "7 days"]
        elif case.setup == "env1d":
            env["UV_EXCLUDE_NEWER"] = "1d"
        elif case.setup in ("toml1d_cli7",):
            extra = ["--exclude-newer", "7 days"]
        elif case.setup == "toml1d_env7":
            env["UV_EXCLUDE_NEWER"] = "7d"
        elif case.setup == "cli1d_optout":
            extra = ["--exclude-newer", "1d", "--exclude-newer-package", "demo=false"]
        elif case.setup == "cli1d_optout_demo":
            extra = ["--exclude-newer", "1d", "--exclude-newer-package", "demo=false"]
        elif case.setup == "cli_invalid":
            extra = ["--exclude-newer", "nonsense"]
        elif case.setup == "sync_env":
            env["UV_EXCLUDE_NEWER"] = "1d"
        elif case.setup == "lock_prime":
            env["UV_EXCLUDE_NEWER"] = "1d"
        elif case.setup == "uvx_env":
            env = {"UV_INDEX_URL": url, "UV_EXCLUDE_NEWER": "1d"}
        elif case.setup == "uvx_off":
            env = {"UV_INDEX_URL": url}

        if case.runner == "uv_pip":
            return run_uv_pip_install(
                workdir,
                index_url=url,
                requirements=_default_py_requirements(case),
                extra_args=extra,
                env=env,
            )
        if case.runner == "uv_sync":
            return run_uv_project(
                workdir,
                ["sync", "--index-url", url, *extra],
                env=env,
            )
        if case.runner == "uv_sync_frozen":
            return run_uv_project(
                workdir,
                ["sync", "--frozen", "--index-url", url],
                env=env,
            )
        if case.runner == "uv_lock_then_sync":
            first = run_uv_project(
                workdir,
                ["lock", "--exclude-newer", "1d", "--index-url", url],
            )
            if first.returncode != 0:
                return first
            second = run_uv_project(
                workdir,
                ["sync", "--frozen", "--index-url", url],
            )
            return CommandResult(
                tuple(first.command) + tuple(second.command),
                second.returncode,
                first.stdout + "\n" + second.stdout,
                first.stderr + "\n" + second.stderr,
            )
        if case.runner == "uvx":
            return run_uvx(
                workdir,
                [
                    "--from",
                    "demo",
                    "--python",
                    "3.12",
                    "python",
                    "-c",
                    'import importlib.metadata as m; print(m.version("demo"))',
                ],
                env=env,
            )
        raise KeyError(case.runner)

    if case.manager == "pip":
        iso = (now - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
        requirements = _default_py_requirements(case)
        if case.setup == "cli1d":
            extra = ["--uploaded-prior-to", "P1D"]
        elif case.setup == "cli3d":
            extra = ["--uploaded-prior-to", "P3D"]
        elif case.setup == "env1d":
            env["PIP_UPLOADED_PRIOR_TO"] = "P1D"
        elif case.setup == "env_cli3d":
            env["PIP_UPLOADED_PRIOR_TO"] = "P1D"
            extra = ["--uploaded-prior-to", "P3D"]
        elif case.setup == "config1d":
            env["PIP_CONFIG_FILE"] = "/work/pip.conf"
        elif case.setup == "config_cli3d":
            env["PIP_CONFIG_FILE"] = "/work/pip.conf"
            extra = ["--uploaded-prior-to", "P3D"]
        elif case.setup == "iso":
            extra = ["--uploaded-prior-to", iso]
        elif case.setup == "cli1d_nodeps":
            extra = ["--uploaded-prior-to", "P1D", "--no-deps"]
        elif case.setup == "cli_invalid":
            extra = ["--uploaded-prior-to", "P1H"]
        elif case.setup in ("req_file_pinned", "req_file_unpinned"):
            requirements = ()
            extra = ["--uploaded-prior-to", "P1D", "-r", "/work/requirements.txt"]
        elif case.setup == "direct_url":
            base_url = url[: -len("/simple")] if url.endswith("/simple") else url
            requirements = (f"{base_url}/files/demo-1.2.0-py3-none-any.whl",)
            extra = ["--uploaded-prior-to", "P1D", "--no-deps"]
        elif case.setup != "off":
            raise KeyError(f"unknown pip setup: {case.setup}")

        if case.runner == "pip_install":
            return run_pip_install(
                workdir,
                index_url=url,
                requirements=requirements,
                extra_args=extra,
                env=env,
            )
        if case.runner == "pip_download":
            return run_pip_command(
                workdir,
                [
                    "download",
                    "--no-cache-dir",
                    "--disable-pip-version-check",
                    "--index-url",
                    url,
                    "--dest",
                    "/work/downloads",
                    *extra,
                    "demo",
                ],
                env=env,
            )
        if case.runner == "pip_wheel":
            return run_pip_command(
                workdir,
                [
                    "wheel",
                    "--no-cache-dir",
                    "--disable-pip-version-check",
                    "--index-url",
                    url,
                    "--wheel-dir",
                    "/work/wheels",
                    *extra,
                    "demo",
                ],
                env=env,
            )
        raise KeyError(case.runner)

    raise KeyError(case.manager)


# ---------------------------------------------------------------------------
# Inspection and evaluation


def _pnpm_virtual_store_packages(workdir: Path, base: Path, name: str, version: str) -> list[tuple[str, str]]:
    package_key = name.replace("/", "+")
    store_dirs = [
        base / "node_modules" / ".pnpm" / f"{package_key}@{version}" / "node_modules",
    ]
    results: list[tuple[str, str]] = []
    for store in store_dirs:
        if not store.is_dir():
            continue
        entries = [entry for entry in store.iterdir() if not entry.name.startswith(".")]
        packages: list[Path] = []
        for entry in entries:
            if entry.name.startswith("@") and entry.is_dir():
                packages.extend(child for child in entry.iterdir() if child.is_dir())
            elif entry.is_dir():
                packages.append(entry)
        for package_dir in packages:
            manifest = package_dir / "package.json"
            if not manifest.exists():
                continue
            try:
                data = json.loads(manifest.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            dep_name = data.get("name")
            dep_version = data.get("version")
            if isinstance(dep_name, str) and isinstance(dep_version, str):
                results.append((dep_name, dep_version))
    return results


def _inspect_js(workdir: Path, package_names: Iterable[str], manager: str) -> dict[str, list[str]]:
    names = list(dict.fromkeys(package_names))
    found: dict[str, set[str]] = {}
    candidates: list[Path] = []
    bases = [workdir, workdir / "packages" / "app"]
    for base in bases:
        for name in names:
            candidates.append(base / "node_modules" / name / "package.json")
            for parent in names:
                candidates.append(base / "node_modules" / parent / "node_modules" / name / "package.json")
    for name in names:
        try:
            candidates.extend(workdir.glob(f"**/node_modules/{name}/package.json"))
        except (OSError, ValueError):
            pass
    ignored_parts = {".pnpm", ".pnpm-store", ".uv-cache", ".uv-tools"}
    seen_paths: set[Path] = set()
    for path in candidates:
        if not path.exists():
            continue
        if set(path.parts) & ignored_parts:
            continue
        if path in seen_paths:
            continue
        seen_paths.add(path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        name = data.get("name")
        version = data.get("version")
        if isinstance(name, str) and isinstance(version, str):
            found.setdefault(name.lower(), set()).add(version)
    if manager == "pnpm":
        # pnpm's virtual store holds packages that were fetched even when the
        # install later failed, so only traverse dependencies of packages that
        # are actually linked into a project's node_modules first.
        queue: list[tuple[str, str, Path]] = []
        base_roots = [workdir, workdir / "packages" / "app"]
        for base in base_roots:
            for name in names:
                for version in sorted(found.get(name.lower(), set())):
                    queue.append((name, version, base))
        visited: set[tuple[str, str, str]] = set()
        while queue:
            name, version, base = queue.pop(0)
            token = (name, version, str(base))
            if token in visited:
                continue
            visited.add(token)
            for dep_name, dep_version in _pnpm_virtual_store_packages(workdir, base, name, version):
                key = dep_name.lower()
                if dep_version not in found.setdefault(key, set()):
                    found[key].add(dep_version)
                    queue.append((dep_name, dep_version, base))
    return {name: sorted(versions) for name, versions in sorted(found.items())}


def _inspect_py(workdir: Path) -> dict[str, list[str]]:
    found: dict[str, set[str]] = {}
    for meta in workdir.rglob("*.dist-info/METADATA"):
        parts = set(meta.parts)
        if parts & {".uv-cache", ".uv-tools", ".config"}:
            continue
        try:
            text = meta.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        name: str | None = None
        version: str | None = None
        for line in text.splitlines():
            if line.startswith("Name: "):
                name = _canonical_py(line[6:].strip())
            elif line.startswith("Version: "):
                version = line[9:].strip()
        if name and version:
            found.setdefault(name, set()).add(version)
    return {name: sorted(versions) for name, versions in sorted(found.items())}


def _inspect_wheels(workdir: Path) -> list[str]:
    wheels: list[str] = []
    for wheel in workdir.rglob("*.whl"):
        parts = set(wheel.parts)
        if parts & {".uv-cache", ".uv-tools", ".config"}:
            continue
        wheels.append(wheel.name)
    return sorted(wheels)


def _cleanup_after_prime(case: scenarios.Case, workdir: Path) -> None:
    del case
    for relative in ("node_modules", ".yarn", ".pnp.cjs", ".pnp.loader.mjs", ".venv", ".uv-venv", "site"):
        _remove(workdir / relative)
    # Remove any nested node_modules left by workspace-ish fixtures.
    for nested in list(workdir.glob("packages/*/node_modules")):
        _remove(nested)


@dataclass
class CaseRun:
    case: scenarios.Case
    manager_version: str
    command: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str
    installed: dict[str, list[str]]
    wheels: list[str]
    duration_s: float
    timestamp: str
    error: str | None = None


def _package_names(case: scenarios.Case, fixture: Mapping[str, Any]) -> list[str]:
    names = set(fixture)
    for name, _ in case.expected_versions:
        names.add(name)
    for name, _ in case.forbidden_versions:
        names.add(name)
    if case.manager in ("npm", "pnpm", "yarn", "bun"):
        names.update({"demo", "root", "child", "other", "boundary", "@probe/scoped", "demo-utils"})
    return sorted(names)


def _truncate(text: str, limit: int = 12000) -> str:
    if len(text) <= limit:
        return text
    return text[: limit // 2] + "\n...[middle truncated]...\n" + text[-(limit // 2) :]


def execute_case(case: scenarios.Case, *, timeout: int = 180) -> CaseRun:
    if not docker_available():
        raise RuntimeError("Docker is not available")
    started = time.monotonic()
    now = datetime.now(timezone.utc)
    timestamp = now.isoformat()
    work_root = _work_root()
    workdir = Path(tempfile.mkdtemp(prefix=f"cooldown-proof-{case.id}-", dir=work_root))
    fixture = scenarios.fixture_packages(case, now)
    manager_version = _manager_version_for(case)
    registry_cls = PyPIRegistry if case.manager in ("uv", "pip") else NpmRegistry
    try:
        with registry_cls(fixture, quiet=True) as registry:
            url = registry.simple_url if isinstance(registry, PyPIRegistry) else registry.url
            if case.prime:
                prepare_case(case, workdir, url, "prime")
                prime = _invoke(case, workdir, url, now, "prime")
                if prime.returncode != 0:
                    error = (
                        "prime step failed: "
                        + _truncate((prime.stdout + "\n" + prime.stderr).strip(), 4000)
                    )
                    return CaseRun(
                        case=case,
                        manager_version=manager_version,
                        command=prime.command,
                        returncode=prime.returncode,
                        stdout=_truncate(prime.stdout),
                        stderr=_truncate(prime.stderr),
                        installed={},
                        wheels=[],
                        duration_s=time.monotonic() - started,
                        timestamp=timestamp,
                        error=error,
                    )
                _cleanup_after_prime(case, workdir)
                prepare_case(case, workdir, url, "test")
            else:
                prepare_case(case, workdir, url, "test")
            result = _invoke(case, workdir, url, now, "test")
        names = _package_names(case, fixture)
        if case.manager in ("uv", "pip"):
            installed = _inspect_py(workdir)
        else:
            installed = _inspect_js(workdir, names, case.manager)
        wheels = _inspect_wheels(workdir)
        return CaseRun(
            case=case,
            manager_version=manager_version,
            command=result.command,
            returncode=result.returncode,
            stdout=_truncate(result.stdout),
            stderr=_truncate(result.stderr),
            installed=installed,
            wheels=wheels,
            duration_s=time.monotonic() - started,
            timestamp=timestamp,
        )
    finally:
        _remove(workdir)


def _manager_version_for(case: scenarios.Case) -> str:
    if case.historical:
        if case.manager == "bun":
            return "1.3.14"
        if case.manager == "pnpm":
            return "10.17.0"
    return _VERSIONS.get(case.manager, "unknown")


_VERSIONS: dict[str, str] = {}


def _parse_version_output(manager: str, text: str) -> str:
    if manager in ("npm", "pnpm", "yarn", "bun"):
        for line in text.splitlines():
            line = line.strip()
            if line and re.fullmatch(r"[0-9]+(?:\.[0-9]+)+[0-9A-Za-z.+-]*", line):
                return line
    if manager == "uv":
        match = re.search(r"\buv\s+([0-9][^\s]*)", text)
        if match:
            return match.group(1)
    if manager == "pip":
        match = re.search(r"\bpip\s+([0-9][^\s]*)", text)
        if match:
            return match.group(1)
    return "unknown"


def collect_versions() -> dict[str, str]:
    versions = {manager: "unknown" for manager in scenarios.MANAGERS}
    if not docker_available():
        return versions
    workdir = Path(tempfile.mkdtemp(prefix="cooldown-proof-versions-", dir=_work_root()))
    try:
        node_result = run_docker(NODE_IMAGE, ["sh", "-lc", "npm --version; pnpm --version; yarn --version"], workdir)
        node_lines = [line.strip() for line in node_result.stdout.splitlines() if line.strip()]
        for manager, index in (("npm", 0), ("pnpm", 1), ("yarn", 2)):
            if node_result.returncode == 0 and len(node_lines) > index:
                versions[manager] = node_lines[index]
        bun_result = run_docker(BUN_IMAGE, ["bun", "--version"], workdir)
        if bun_result.returncode == 0:
            versions["bun"] = bun_result.stdout.strip().splitlines()[-1] if bun_result.stdout.strip() else "unknown"
        python_result = run_docker(
            PYTHON_IMAGE,
            ["sh", "-lc", "python -m pip --version; uv --version"],
            workdir,
        )
        if python_result.returncode == 0:
            for line in python_result.stdout.splitlines():
                if line.startswith("pip "):
                    versions["pip"] = _parse_version_output("pip", line)
                elif line.startswith("uv "):
                    versions["uv"] = _parse_version_output("uv", line)
    finally:
        _remove(workdir)
    return versions


def set_versions_for_tests(versions: Mapping[str, str]) -> None:
    _VERSIONS.clear()
    _VERSIONS.update(versions)


def _matches_text_or_wheel(case: scenarios.Case, run: CaseRun) -> tuple[bool, str]:
    if case.expect_success:
        if run.returncode != 0:
            return False, f"expected success, got rc={run.returncode}"
    else:
        if run.returncode == 0:
            return False, "expected failure, got rc=0"
    for package, version in case.expected_versions:
        key = _canonical_py(package) if case.manager in ("uv", "pip") else package.lower()
        values = run.installed.get(key, [])
        if version not in values:
            return False, f"expected {package}=={version}, found {values or 'not installed'}"
    for package, version in case.forbidden_versions:
        key = _canonical_py(package) if case.manager in ("uv", "pip") else package.lower()
        if version in run.installed.get(key, []):
            return False, f"forbidden {package}=={version} was installed"
    for needle in case.expected_stdout:
        if needle not in run.stdout:
            return False, f"stdout missing {needle!r}"
    for needle in case.forbidden_stdout:
        if needle in run.stdout:
            return False, f"stdout contained forbidden {needle!r}"
    for needle in case.expected_wheels:
        if not any(needle in wheel for wheel in run.wheels):
            return False, f"wheel matching {needle!r} missing ({run.wheels})"
    for needle in case.forbidden_wheels:
        if any(needle in wheel for wheel in run.wheels):
            return False, f"forbidden wheel matching {needle!r} found ({run.wheels})"
    return True, "matched"


def evaluate_case(case: scenarios.Case, run: CaseRun) -> dict[str, Any]:
    expected = {
        "success": case.expect_success,
        "versions": dict(case.expected_versions),
        "forbidden_versions": dict(case.forbidden_versions),
        "stdout": list(case.expected_stdout),
        "forbidden_stdout": list(case.forbidden_stdout),
        "wheels": list(case.expected_wheels),
        "forbidden_wheels": list(case.forbidden_wheels),
    }
    actual = {
        "success": run.returncode == 0,
        "returncode": run.returncode,
        "versions": run.installed,
        "wheels": run.wheels,
        "stdout_excerpt": run.stdout.strip()[-800:],
        "stderr_excerpt": run.stderr.strip()[-800:],
    }
    if run.error:
        return {
            "matched": False,
            "status": "error",
            "classification": "error",
            "expected": expected,
            "actual": {**actual, "error": run.error},
            "detail": run.error,
        }
    matched, detail = _matches_text_or_wheel(case, run)
    if matched:
        status = "matched"
        classification = case.classification
    elif case.known_bug_issue:
        status = "known_bug"
        classification = "known_bug"
    else:
        status = "violation"
        classification = "violation"
    return {
        "matched": matched,
        "status": status,
        "classification": classification,
        "expected": expected,
        "actual": actual,
        "detail": detail,
    }


# ---------------------------------------------------------------------------
# SQLite storage


class Store:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=FULL")
        self._create()

    def _create(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                status TEXT NOT NULL,
                metadata_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS results (
                run_id INTEGER NOT NULL,
                case_id TEXT NOT NULL,
                manager TEXT NOT NULL,
                manager_version TEXT NOT NULL,
                status TEXT NOT NULL,
                classification TEXT NOT NULL,
                matched INTEGER NOT NULL,
                expected_json TEXT NOT NULL,
                actual_json TEXT NOT NULL,
                detail TEXT,
                returncode INTEGER,
                command_json TEXT,
                stdout TEXT,
                stderr TEXT,
                installed_json TEXT,
                wheels_json TEXT,
                duration_s REAL,
                timestamp TEXT,
                error TEXT,
                doc_url TEXT,
                note TEXT,
                historical INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (run_id, case_id)
            );
            """
        )
        self.conn.commit()

    def create_run(self, case_ids: Sequence[str], metadata: Mapping[str, Any]) -> int:
        meta = dict(metadata)
        meta["case_ids"] = list(case_ids)
        cur = self.conn.execute(
            "INSERT INTO runs(started_at, status, metadata_json) VALUES (?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), "running", json.dumps(meta, sort_keys=True)),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def latest_resumable(self, case_ids: Sequence[str]) -> int | None:
        rows = self.conn.execute(
            "SELECT id, metadata_json FROM runs WHERE status IN ('running', 'interrupted') ORDER BY id DESC"
        ).fetchall()
        wanted = list(case_ids)
        for row in rows:
            try:
                meta = json.loads(row["metadata_json"])
            except json.JSONDecodeError:
                continue
            if meta.get("case_ids") == wanted:
                return int(row["id"])
        return None

    def latest_run_id(self) -> int | None:
        row = self.conn.execute("SELECT id FROM runs ORDER BY id DESC LIMIT 1").fetchone()
        return int(row["id"]) if row else None

    def get_run(self, run_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()

    def completed_case_ids(self, run_id: int) -> set[str]:
        rows = self.conn.execute("SELECT case_id FROM results WHERE run_id = ?", (run_id,)).fetchall()
        return {str(row["case_id"]) for row in rows}

    def add_result(self, run_id: int, case: scenarios.Case, evaluation: Mapping[str, Any]) -> None:
        actual = evaluation.get("actual", {})
        self.conn.execute(
            """
            INSERT OR REPLACE INTO results(
                run_id, case_id, manager, manager_version, status, classification, matched,
                expected_json, actual_json, detail, returncode, command_json, stdout, stderr,
                installed_json, wheels_json, duration_s, timestamp, error, doc_url, note, historical
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                case.id,
                case.manager,
                evaluation.get("manager_version", "unknown"),
                evaluation["status"],
                evaluation["classification"],
                1 if evaluation["matched"] else 0,
                json.dumps(evaluation["expected"], sort_keys=True),
                json.dumps(evaluation["actual"], sort_keys=True),
                evaluation.get("detail"),
                evaluation.get("returncode"),
                json.dumps(list(evaluation.get("command", ())), sort_keys=False),
                evaluation.get("stdout"),
                evaluation.get("stderr"),
                json.dumps(actual.get("versions", {}), sort_keys=True),
                json.dumps(actual.get("wheels", []), sort_keys=True),
                evaluation.get("duration_s"),
                evaluation.get("timestamp"),
                actual.get("error"),
                case.doc_url,
                case.note,
                1 if case.historical else 0,
            ),
        )
        self.conn.commit()

    def finish_run(self, run_id: int, status: str) -> None:
        self.conn.execute(
            "UPDATE runs SET finished_at = ?, status = ? WHERE id = ?",
            (datetime.now(timezone.utc).isoformat(), status, run_id),
        )
        self.conn.commit()

    def get_results(self, run_id: int) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM results WHERE run_id = ? ORDER BY case_id",
            (run_id,),
        ).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            for key in ("expected_json", "actual_json", "command_json", "installed_json", "wheels_json"):
                item[key] = json.loads(item[key]) if item.get(key) else None
            results.append(item)
        return results

    def close(self) -> None:
        self.conn.close()


# ---------------------------------------------------------------------------
# Run orchestration


def run_matrix(
    db_path: Path | str,
    *,
    include_known_bugs: bool = False,
    resume: bool = False,
    case_ids: Sequence[str] | None = None,
    manager: str | None = None,
    timeout: int = 180,
    progress: Any = None,
) -> tuple[int, list[dict[str, Any]]]:
    cases = list(scenarios.cases_for_run(include_known_bugs=include_known_bugs))
    if manager:
        cases = [case for case in cases if case.manager == manager]
    if case_ids:
        wanted = set(case_ids)
        cases = [case for case in cases if case.id in wanted]
    if not cases:
        raise ValueError("no cases selected")
    store = Store(db_path)
    try:
        planned = [case.id for case in cases]
        run_id: int | None = None
        if resume:
            run_id = store.latest_resumable(planned)
        if run_id is None:
            versions = collect_versions()
            _VERSIONS.clear()
            _VERSIONS.update(versions)
            metadata = {
                "versions": versions,
                "include_known_bugs": include_known_bugs,
                "docker_images": {
                    "node": NODE_IMAGE,
                    "bun": BUN_IMAGE,
                    "python": PYTHON_IMAGE,
                    "bun_repro": BUN_REPRO_IMAGE,
                    "pnpm10": PNPM10_IMAGE,
                },
            }
            run_id = store.create_run(planned, metadata)
        else:
            row = store.get_run(run_id)
            metadata = json.loads(row["metadata_json"])
            _VERSIONS.clear()
            _VERSIONS.update(metadata.get("versions", {}))
        completed = store.completed_case_ids(run_id)
        total = len(cases)
        try:
            for index, case in enumerate(cases, start=1):
                if case.id in completed:
                    if progress:
                        progress(f"[{index}/{total}] {case.id}: already recorded, skipping")
                    continue
                if progress:
                    progress(f"[{index}/{total}] {case.id}: running...")
                try:
                    run = execute_case(case, timeout=timeout)
                    evaluation = evaluate_case(case, run)
                    evaluation.update(
                        {
                            "manager_version": run.manager_version,
                            "returncode": run.returncode,
                            "command": run.command,
                            "stdout": run.stdout,
                            "stderr": run.stderr,
                            "duration_s": run.duration_s,
                            "timestamp": run.timestamp,
                        }
                    )
                except Exception as exc:  # pragma: no cover - exercised via subprocess failures
                    expected = {
                        "success": case.expect_success,
                        "versions": dict(case.expected_versions),
                        "forbidden_versions": dict(case.forbidden_versions),
                        "stdout": list(case.expected_stdout),
                        "forbidden_stdout": list(case.forbidden_stdout),
                        "wheels": list(case.expected_wheels),
                        "forbidden_wheels": list(case.forbidden_wheels),
                    }
                    evaluation = {
                        "matched": False,
                        "status": "error",
                        "classification": "error",
                        "expected": expected,
                        "actual": {"error": f"{type(exc).__name__}: {exc}"},
                        "detail": f"{type(exc).__name__}: {exc}",
                        "manager_version": _manager_version_for(case),
                        "returncode": None,
                        "command": (),
                        "stdout": "",
                        "stderr": "",
                        "duration_s": 0.0,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                store.add_result(run_id, case, evaluation)
                if progress:
                    progress(
                        f"[{index}/{total}] {case.id}: {evaluation['status']} "
                        f"({evaluation['classification']}) {evaluation.get('detail', '')}"
                    )
            store.finish_run(run_id, "completed")
        except KeyboardInterrupt:
            store.finish_run(run_id, "interrupted")
            raise
        results = store.get_results(run_id)
        return run_id, results
    finally:
        store.close()
