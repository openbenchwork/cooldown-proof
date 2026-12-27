import json
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cooldown_proof.registry import NpmPackage, NpmRegistry, NpmRelease
from cooldown_proof.runners import docker_available, run_npm

pytestmark = [
    pytest.mark.docker,
    pytest.mark.skipif(not docker_available(), reason="docker not available"),
]


def _package() -> NpmPackage:
    now = datetime.now(timezone.utc)
    return NpmPackage(
        "demo",
        (
            NpmRelease("1.0.0", now - timedelta(days=10)),
            NpmRelease("1.1.0", now - timedelta(hours=1)),
        ),
        latest="1.1.0",
    )


def _installed_version(workdir: Path) -> str:
    return json.loads((workdir / "node_modules" / "demo" / "package.json").read_text())["version"]


def test_npm_cooldown_selects_older_version():
    workdir = Path(tempfile.mkdtemp(prefix="cooldown-proof-npm-"))
    with NpmRegistry({"demo": _package()}) as registry:
        (workdir / "package.json").write_text(
            json.dumps({"name": "probe", "version": "1.0.0", "dependencies": {"demo": "^1.0.0"}})
        )
        (workdir / ".npmrc").write_text(f"registry={registry.url}\nmin-release-age=1\n")
        result = run_npm(workdir)
    assert result.returncode == 0, result.stderr
    assert _installed_version(workdir) == "1.0.0"


def test_npm_without_cooldown_selects_newest_version():
    workdir = Path(tempfile.mkdtemp(prefix="cooldown-proof-npm-"))
    with NpmRegistry({"demo": _package()}) as registry:
        (workdir / "package.json").write_text(
            json.dumps({"name": "probe", "version": "1.0.0", "dependencies": {"demo": "^1.0.0"}})
        )
        (workdir / ".npmrc").write_text(f"registry={registry.url}\n")
        result = run_npm(workdir)
    assert result.returncode == 0, result.stderr
    assert _installed_version(workdir) == "1.1.0"


def test_npm_exact_recent_version_fails_under_cooldown():
    workdir = Path(tempfile.mkdtemp(prefix="cooldown-proof-npm-"))
    with NpmRegistry({"demo": _package()}) as registry:
        (workdir / "package.json").write_text(
            json.dumps({"name": "probe", "version": "1.0.0", "dependencies": {"demo": "1.1.0"}})
        )
        (workdir / ".npmrc").write_text(f"registry={registry.url}\nmin-release-age=1\n")
        result = run_npm(workdir)
    assert result.returncode != 0
    assert not (workdir / "node_modules" / "demo").exists()
