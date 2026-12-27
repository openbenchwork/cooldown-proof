from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import threading
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import quote, unquote


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _dist_name(name: str) -> str:
    return re.sub(r"[-_.]+", "_", name).lower()


@dataclass(frozen=True)
class PyRelease:
    version: str
    uploaded_at: datetime
    requires_dist: tuple[str, ...] = ()


@dataclass(frozen=True)
class PyPackage:
    name: str
    releases: tuple[PyRelease, ...]
    include_time: bool = True
    missing_time_versions: frozenset[str] = frozenset()


class PyPIRegistry:
    """Small loopback PEP 691/700 simple-index server with controlled upload times."""

    def __init__(
        self,
        packages: dict[str, PyPackage],
        *,
        host: str = "127.0.0.1",
        port: int = 0,
        quiet: bool = True,
    ) -> None:
        self.packages = {name.lower(): package for name, package in packages.items()}
        self.host = host
        self.quiet = quiet
        self._files: dict[str, tuple[bytes, str]] = {}
        self._metadata: dict[str, list[dict[str, Any]]] = {}
        for package in self.packages.values():
            self._metadata[package.name.lower()] = []
            for release in package.releases:
                filename, data, sha256 = self._make_wheel(package, release)
                self._files[filename] = (data, sha256)
                entry: dict[str, Any] = {
                    "filename": filename,
                    "hashes": {"sha256": sha256},
                    "requires-python": ">=3.8",
                }
                if package.include_time and release.version not in package.missing_time_versions:
                    entry["_upload_time"] = _iso(release.uploaded_at)
                self._metadata[package.name.lower()].append(entry)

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
                path = unquote(self.path.split("?", 1)[0])
                if path.startswith("/files/"):
                    filename = path[len("/files/") :]
                    item = registry._files.get(filename)
                    if item is None:
                        self._send(404, b"not found", "text/plain")
                        return
                    self._send(200, item[0], "application/octet-stream")
                    return
                if path in ("/simple", "/simple/"):
                    names = sorted(registry.packages)
                    links = "".join(f'<a href="/simple/{quote(n)}/">{n}</a>\n' for n in names)
                    body = f"<!DOCTYPE html><html><body>{links}</body></html>".encode()
                    self._send(200, body, "text/html; charset=utf-8")
                    return
                if path.startswith("/simple/"):
                    name = path[len("/simple/") :].strip("/").lower()
                    package = registry.packages.get(name)
                    if package is None:
                        self._send(404, b"not found", "text/plain")
                        return
                    accept = self.headers.get("Accept", "")
                    if "application/vnd.pypi.simple.v1+json" in accept:
                        entries = []
                        for entry in registry._metadata[name]:
                            item = {k: v for k, v in entry.items() if k != "_upload_time"}
                            item["url"] = f"{registry.url}/files/{quote(entry['filename'])}"
                            if "_upload_time" in entry:
                                item["upload-time"] = entry["_upload_time"]
                            entries.append(item)
                        body = json.dumps(
                            {
                                "meta": {"api-version": "1.0"},
                                "name": package.name,
                                "versions": [release.version for release in package.releases],
                                "files": entries,
                            }
                        ).encode("utf-8")
                        self._send(200, body, "application/vnd.pypi.simple.v1+json")
                        return
                    links = "".join(
                        f'<a href="{registry.url}/files/{quote(entry["filename"])}">{entry["filename"]}</a>\n'
                        for entry in registry._metadata[name]
                    )
                    body = f"<!DOCTYPE html><html><body>{links}</body></html>".encode("utf-8")
                    self._send(200, body, "text/html; charset=utf-8")
                    return
                self._send(404, b"not found", "text/plain")

        self._server = ThreadingHTTPServer((host, port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self.port = int(self._server.server_address[1])
        self.url = f"http://{host}:{self.port}"
        self.simple_url = f"{self.url}/simple"

    @staticmethod
    def _make_wheel(package: PyPackage, release: PyRelease) -> tuple[str, bytes, str]:
        dist = _dist_name(package.name)
        module = dist
        filename = f"{dist}-{release.version}-py3-none-any.whl"
        dist_info = f"{dist}-{release.version}.dist-info"
        metadata_lines = [
            "Metadata-Version: 2.1",
            f"Name: {package.name}",
            f"Version: {release.version}",
        ]
        for requirement in release.requires_dist:
            metadata_lines.append(f"Requires-Dist: {requirement}")
        metadata = "\n".join(metadata_lines) + "\n"
        wheel = (
            "Wheel-Version: 1.0\n"
            "Generator: cooldown-proof\n"
            "Root-Is-Purelib: true\n"
            "Tag: py3-none-any\n"
        )
        files: list[tuple[str, bytes]] = [
            (f"{module}/__init__.py", b"__version__ = " + json.dumps(release.version).encode() + b"\n"),
            (f"{dist_info}/METADATA", metadata.encode("utf-8")),
            (f"{dist_info}/WHEEL", wheel.encode("utf-8")),
        ]
        record_lines = []
        for path, content in files:
            digest = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode("ascii").rstrip("=")
            record_lines.append(f"{path},sha256={digest},{len(content)}")
        record_lines.append(f"{dist_info}/RECORD,,")
        files.append((f"{dist_info}/RECORD", ("\n".join(record_lines) + "\n").encode("utf-8")))
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path, content in files:
                info = zipfile.ZipInfo(path)
                info.date_time = (1980, 1, 1, 0, 0, 0)
                archive.writestr(info, content)
        data = buffer.getvalue()
        return filename, data, hashlib.sha256(data).hexdigest()

    def start(self) -> "PyPIRegistry":
        self._thread.start()
        return self

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    def __enter__(self) -> "PyPIRegistry":
        return self.start()

    def __exit__(self, *exc: object) -> None:
        self.stop()
