import json
import urllib.request
from datetime import datetime, timedelta, timezone

from cooldown_proof.registry import NpmPackage, NpmRegistry, NpmRelease


def _package(include_time: bool = True) -> NpmPackage:
    now = datetime.now(timezone.utc)
    return NpmPackage(
        "demo",
        (
            NpmRelease("1.0.0", now - timedelta(days=10)),
            NpmRelease("1.1.0", now - timedelta(hours=1)),
        ),
        latest="1.1.0",
        include_time=include_time,
    )


def test_packument_contains_versions_and_times():
    package = _package()
    with NpmRegistry({"demo": package}) as registry:
        with urllib.request.urlopen(f"{registry.url}/demo") as response:
            data = json.loads(response.read())
        assert data["name"] == "demo"
        assert data["dist-tags"]["latest"] == "1.1.0"
        assert set(data["versions"]) == {"1.0.0", "1.1.0"}
        assert "1.1.0" in data["time"]
        tarball = data["versions"]["1.1.0"]["dist"]["tarball"]
        with urllib.request.urlopen(tarball) as response:
            raw = response.read()
        assert raw[:2] == b"\x1f\x8b"


def test_packument_can_omit_time():
    with NpmRegistry({"demo": _package(include_time=False)}) as registry:
        with urllib.request.urlopen(f"{registry.url}/demo") as response:
            data = json.loads(response.read())
        assert "time" not in data
