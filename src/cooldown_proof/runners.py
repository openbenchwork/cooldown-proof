from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

NODE_IMAGE = os.environ.get("COOLDOWN_PROOF_NODE_IMAGE", "cooldown-proof-node:dev")
BUN_IMAGE = os.environ.get("COOLDOWN_PROOF_BUN_IMAGE", "oven/bun:1.5.0")
PYTHON_IMAGE = os.environ.get("COOLDOWN_PROOF_PYTHON_IMAGE", "cooldown-proof-python:dev")
BUN_REPRO_IMAGE = os.environ.get("COOLDOWN_PROOF_BUN_REPRO_IMAGE", "oven/bun:1.3.14")
PNPM10_IMAGE = os.environ.get("COOLDOWN_PROOF_PNPM10_IMAGE", "cooldown-proof-node-pnpm10:dev")


@dataclass(frozen=True)
class CommandResult:
    command: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str


def docker_available() -> bool:
    return shutil.which("docker") is not None


def run_docker(
    image: str,
    command: Sequence[str],
    workdir: Path,
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    """Run a command in a disposable, resource-bounded Docker container.

    The container shares the host network namespace because synthetic
    registries only listen on loopback. CPU and memory are capped; /tmp is a
    bounded tmpfs with exec enabled so package binaries can run there.
    """
    uid = os.getuid()
    gid = os.getgid()
    args = [
        "docker",
        "run",
        "--rm",
        "--network",
        "host",
        "--cpus",
        "2",
        "--memory",
        "2g",
        "--user",
        f"{uid}:{gid}",
        "--tmpfs",
        "/tmp:rw,exec,size=512m,mode=1777",
        "-v",
        f"{workdir}:/work",
        "-w",
        "/work",
        "-e",
        "HOME=/tmp/home",
        "-e",
        "NO_COLOR=1",
    ]
    for key, value in (env or {}).items():
        args.extend(["-e", f"{key}={value}"])
    args.append(image)
    args.extend(command)
    completed = subprocess.run(
        args,
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    return CommandResult(tuple(args), completed.returncode, completed.stdout, completed.stderr)


def _npm_env(env: Mapping[str, str] | None) -> dict[str, str]:
    merged = {"npm_config_cache": "/tmp/npm-cache"}
    if env:
        merged.update({key: str(value) for key, value in env.items()})
    return merged


def run_npm_command(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    return run_docker(NODE_IMAGE, ["npm", *args], workdir, env=_npm_env(env), timeout=timeout)


def run_npm(
    workdir: Path,
    *,
    extra_args: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    return run_npm_command(
        workdir,
        ["install", "--ignore-scripts", "--no-audit", "--no-fund", *extra_args],
        env=env,
        timeout=timeout,
    )


def run_npx(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    return run_docker(NODE_IMAGE, ["npx", *args], workdir, env=_npm_env(env), timeout=timeout)


def run_pnpm_command(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
    image: str | None = None,
) -> CommandResult:
    return run_docker(image or NODE_IMAGE, ["pnpm", *args], workdir, env=env, timeout=timeout)


def run_pnpm(
    workdir: Path,
    *,
    extra_args: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
    image: str | None = None,
) -> CommandResult:
    return run_pnpm_command(
        workdir,
        ["install", "--ignore-scripts", *extra_args],
        env=env,
        timeout=timeout,
        image=image,
    )


def run_yarn_command(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    return run_docker(NODE_IMAGE, ["yarn", *args], workdir, env=env, timeout=timeout)


def run_yarn(
    workdir: Path,
    *,
    extra_args: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    return run_yarn_command(
        workdir,
        ["install", "--mode=skip-build", *extra_args],
        env=env,
        timeout=timeout,
    )


def _bun_env(env: Mapping[str, str] | None) -> dict[str, str]:
    merged = {"BUN_INSTALL_CACHE_DIR": "/tmp/bun-cache"}
    if env:
        merged.update({key: str(value) for key, value in env.items()})
    return merged


def run_bun_command(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
    image: str | None = None,
) -> CommandResult:
    return run_docker(image or BUN_IMAGE, ["bun", *args], workdir, env=_bun_env(env), timeout=timeout)


def run_bun(
    workdir: Path,
    *,
    extra_args: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
    image: str | None = None,
) -> CommandResult:
    return run_bun_command(
        workdir,
        ["install", "--ignore-scripts", *extra_args],
        env=env,
        timeout=timeout,
        image=image,
    )


def run_bunx(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
    image: str | None = None,
) -> CommandResult:
    return run_docker(image or BUN_IMAGE, ["bunx", *args], workdir, env=_bun_env(env), timeout=timeout)


def _uv_env(env: Mapping[str, str] | None) -> dict[str, str]:
    merged = {
        "UV_CACHE_DIR": "/tmp/uv-cache",
        "UV_TOOL_DIR": "/tmp/uv-tools",
        "UV_TOOL_BIN_DIR": "/tmp/uv-bin",
        "XDG_CONFIG_HOME": "/tmp/uv-config",
        "UV_PYTHON_DOWNLOADS": "never",
        "UV_LINK_MODE": "copy",
    }
    if env:
        merged.update({key: str(value) for key, value in env.items()})
    return merged


def run_uv_command(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    return run_docker(PYTHON_IMAGE, ["uv", *args], workdir, env=_uv_env(env), timeout=timeout)


def run_uv_pip_install(
    workdir: Path,
    *,
    index_url: str,
    requirements: Sequence[str] = ("demo",),
    extra_args: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    """Run uv pip install in a fresh disposable venv inside the pinned image."""
    venv = workdir / ".uv-venv"
    if venv.exists():
        shutil.rmtree(venv)
    create = run_uv_command(
        workdir,
        ["venv", "--python", "3.12", "/work/.uv-venv"],
        env=env,
        timeout=timeout,
    )
    if create.returncode != 0:
        return create
    command = [
        "pip",
        "install",
        "--python",
        "/work/.uv-venv/bin/python",
        "--no-cache",
        "--index-url",
        index_url,
        *extra_args,
        *requirements,
    ]
    return run_uv_command(workdir, command, env=env, timeout=timeout)


def run_uv_project(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    return run_uv_command(workdir, args, env=env, timeout=timeout)


def run_uvx(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    return run_uv_command(workdir, ["tool", "run", *args], env=env, timeout=timeout)


def run_pip_command(
    workdir: Path,
    args: Sequence[str],
    *,
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    base_env = {"PIP_DISABLE_PIP_VERSION_CHECK": "1", "PIP_ROOT_USER_ACTION": "ignore"}
    if env:
        base_env.update({key: str(value) for key, value in env.items()})
    return run_docker(PYTHON_IMAGE, ["python", "-m", "pip", *args], workdir, env=base_env, timeout=timeout)


def run_pip_install(
    workdir: Path,
    *,
    index_url: str,
    requirements: Sequence[str] = ("demo",),
    extra_args: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
    timeout: int = 180,
) -> CommandResult:
    """Run pip 26.x inside the pinned Python image, installing into /work/site."""
    return run_pip_command(
        workdir,
        [
            "install",
            "--no-cache-dir",
            "--disable-pip-version-check",
            "--root-user-action=ignore",
            "--index-url",
            index_url,
            "--target",
            "/work/site",
            *extra_args,
            *requirements,
        ],
        env=env,
        timeout=timeout,
    )
