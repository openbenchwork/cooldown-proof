from __future__ import annotations

import base64
import hashlib
import io
import json
import tarfile
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import quote, unquote


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class NpmRelease:
    version: str
    published_at: datetime
    dependencies: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class NpmPackage:
    name: str
    releases: tuple[NpmRelease, ...]
    latest: str | None = None
    include_time: bool = True
    missing_time_versions: frozenset[str] = frozenset()
    time_overrides: tuple[tuple[str, str], ...] = ()
    bin_name: str | None = None

    def latest_version(self) -> str:
        if self.latest is not None:
            return self.latest
        return self.releases[-1].version


class NpmRegistry:
    """Small loopback npm-compatible registry with controlled publish times."""

    def __init__(
        self,
        packages: dict[str, NpmPackage],
        *,
        host: str = "127.0.0.1",
        port: int = 0,
        quiet: bool = True,
    ) -> None:
        self.packages = dict(packages)
        self.host = host
        self.quiet = quiet
        self._tarballs: dict[tuple[str, str], bytes] = {}
        self._hashes: dict[tuple[str, str], tuple[str, str]] = {}
        for package in self.packages.values():
            for release in package.releases:
                data = self._make_tarball(package, release)
                self._tarballs[(package.name, release.version)] = data
                sha1 = hashlib.sha1(data).hexdigest()
                sha512 = base64.b64encode(hashlib.sha512(data).digest()).decode("ascii")
                self._hashes[(package.name, release.version)] = (sha1, f"sha512-{sha512}")

        registry = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
                if not registry.quiet:
                    super().log_message(fmt, *args)

            def _send(self, status: int, body: bytes, content_type: str) -> None:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if self.command != "HEAD":
                    try:
                        self.wfile.write(body)
                    except (BrokenPipeError, ConnectionResetError):
                        pass

            def do_HEAD(self) -> None:  # noqa: N802
                self.do_GET()

            def do_GET(self) -> None:  # noqa: N802
                path = self.path.split("?", 1)[0]
                if path == "/-/ping":
                    self._send(200, b"{}", "application/json")
                    return
                if path.startswith("/tarballs/"):
                    parts = path.split("/")
                    if len(parts) != 5 or parts[-1] != "package.tgz":
                        self._send(404, b"not found", "text/plain")
                        return
                    name = unquote(parts[2])
                    version = unquote(parts[3])
                    data = registry._tarballs.get((name, version))
                    if data is None:
                        self._send(404, b"not found", "text/plain")
                        return
                    self._send(200, data, "application/octet-stream")
                    return

                name = unquote(path.lstrip("/"))
                package = registry.packages.get(name)
                if package is None:
                    self._send(404, b'{"error":"not found"}', "application/json")
                    return
                body = json.dumps(registry._packument(package)).encode("utf-8")
                self._send(200, body, "application/json")

        self._server = ThreadingHTTPServer((host, port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self.port = int(self._server.server_address[1])
        self.url = f"http://{host}:{self.port}"

    @staticmethod
    def _make_tarball(package: NpmPackage, release: NpmRelease) -> bytes:
        package_json: dict[str, Any] = {
            "name": package.name,
            "version": release.version,
            "main": "index.js",
            "dependencies": dict(release.dependencies),
        }
        files: list[tuple[str, bytes, int]] = [
            ("package/package.json", json.dumps(package_json, sort_keys=True).encode("utf-8"), 0o644),
            ("package/index.js", b"module.exports = {};\n", 0o644),
        ]
        if package.bin_name is not None:
            package_json["bin"] = {package.bin_name: "cli.js"}
            files[0] = (
                "package/package.json",
                json.dumps(package_json, sort_keys=True).encode("utf-8"),
                0o644,
            )
            cli = (
                "#!/bin/sh\n"
                "':' //; if command -v node >/dev/null 2>&1; "
                'then exec node "$0" "$@"; else exec bun "$0" "$@"; fi\n'
                f'console.log("{release.version}");\n'
            ).encode("utf-8")
            files.append(("package/cli.js", cli, 0o755))
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
            for relative, content, mode in files:
                info = tarfile.TarInfo(relative)
                info.size = len(content)
                info.mtime = 0
                info.mode = mode
                archive.addfile(info, io.BytesIO(content))
        return buffer.getvalue()

    def _packument(self, package: NpmPackage) -> dict[str, Any]:
        versions: dict[str, Any] = {}
        for release in package.releases:
            sha1, integrity = self._hashes[(package.name, release.version)]
            versions[release.version] = {
                "name": package.name,
                "version": release.version,
                "main": "index.js",
                "dependencies": dict(release.dependencies),
                "dist": {
                    "shasum": sha1,
                    "integrity": integrity,
                    "tarball": (
                        f"{self.url}/tarballs/{quote(package.name, safe='')}/"
                        f"{quote(release.version, safe='')}/package.tgz"
                    ),
                },
            }
            if package.bin_name is not None:
                versions[release.version]["bin"] = {package.bin_name: "cli.js"}
        result: dict[str, Any] = {
            "name": package.name,
            "dist-tags": {"latest": package.latest_version()},
            "versions": versions,
        }
        if package.include_time and package.releases:
            overrides = dict(package.time_overrides)
            times: dict[str, str] = {}
            valid_published: list[str] = []
            for release in package.releases:
                if release.version not in package.missing_time_versions:
                    valid_published.append(_iso(release.published_at))
                if release.version in package.missing_time_versions:
                    continue
                times[release.version] = overrides.get(release.version, _iso(release.published_at))
            if times:
                result["time"] = {
                    "created": min(valid_published) if valid_published else "",
                    "modified": max(valid_published) if valid_published else "",
                    **times,
                }
            else:
                result["time"] = {}
        return result

    def start(self) -> "NpmRegistry":
        self._thread.start()
        return self

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    def __enter__(self) -> "NpmRegistry":
        return self.start()

    def __exit__(self, *exc: object) -> None:
        self.stop()
