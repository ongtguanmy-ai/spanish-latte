"""Ephemeral loopback HTTP server with subpath mounting, leak trapping, and strict MIME types."""

from __future__ import annotations

import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

MIME_TYPES: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".webm": "audio/webm",
    ".mp4": "audio/mp4",
    ".webp": "image/webp",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".ico": "image/x-icon",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
}

_FALLBACK_MIME = "application/octet-stream"


def normalize_subpath(raw: str | None) -> str:
    """Normalize a mount subpath to start and end with '/' and reject unsafe tokens."""
    if raw is None:
        return "/"
    if not isinstance(raw, str):
        raise ValueError(f"Invalid subpath type: {type(raw).__name__}")
    val = raw.strip()
    if not val or val == "/":
        return "/"
    candidates = [val]
    cur = val
    for _ in range(5):
        nxt = urllib.parse.unquote(cur)
        if nxt == cur:
            break
        candidates.append(nxt)
        cur = nxt
    if urllib.parse.unquote(cur) != cur:
        raise ValueError(f"Invalid subpath {raw!r}: excessive percent-encoding depth")
    for cand in candidates:
        low_cand = cand.lower()
        for forbidden in ("?", "#", "\\", "\x00", "%2f"):
            if forbidden in low_cand:
                raise ValueError(f"Invalid subpath {raw!r}: contains {forbidden!r}")
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F or ch.isspace() for ch in cand):
            raise ValueError(f"Invalid subpath {raw!r}: contains whitespace or control character")
        for part in cand.split("/"):
            if part in (".", ".."):
                raise ValueError(f"Invalid subpath {raw!r}: traversal segment {part!r}")
    parts = [p for p in cur.split("/") if p]
    if not parts:
        return "/"
    return "/" + "/".join(parts) + "/"


def _is_sensitive_segment(seg: str) -> bool:
    """Block .git, .agents, and .env* case-insensitively while permitting .nojekyll."""
    low = seg.lower()
    if low == ".nojekyll":
        return False
    return low == ".git" or low == ".agents" or low.startswith(".env")


def _mime_for(path: Path) -> str:
    return MIME_TYPES.get(path.suffix.lower(), _FALLBACK_MIME)


class StaticAppServer:
    """Thread-safe ephemeral static server supporting root / and subpath mounting."""

    def __init__(self, webroot: Path | str, subpath: str = "/", verbose: bool = False) -> None:
        root_path = Path(webroot).resolve()
        if not root_path.exists() or not root_path.is_dir():
            raise ValueError(f"Webroot does not exist or is not a directory: {webroot}")
        self.webroot: Path = root_path
        self.subpath: str = normalize_subpath(subpath)
        self.verbose: bool = verbose
        self._lock = threading.Lock()
        self._blocked_leaks: list[tuple[str, str, int]] = []
        self._requests: list[tuple[str, str, int]] = []
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.port: int = 0

    @property
    def origin(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    @property
    def url(self) -> str:
        return f"{self.origin}{self.subpath}"

    @property
    def blocked_leaks(self) -> list[tuple[str, str, int]]:
        with self._lock:
            return list(self._blocked_leaks)

    def leak_count(self) -> int:
        with self._lock:
            return len(self._blocked_leaks)

    def snapshot_leaks(self, start_idx: int = 0) -> list[tuple[str, str, int]]:
        with self._lock:
            return list(self._blocked_leaks[start_idx:])

    def request_count(self) -> int:
        with self._lock:
            return len(self._requests)

    def snapshot_requests(self, start_idx: int = 0) -> list[tuple[str, str, int]]:
        with self._lock:
            return list(self._requests[start_idx:])

    def _record_leak(self, method: str, path: str, status: int) -> None:
        with self._lock:
            self._blocked_leaks.append((method, path, status))

    def _record_request(self, method: str, path: str, status: int) -> None:
        with self._lock:
            self._requests.append((method, path, status))

    def _build_handler(self) -> type[BaseHTTPRequestHandler]:
        owner = self
        webroot = self.webroot
        subpath = self.subpath
        subpath_no_slash = subpath.rstrip("/")
        verbose = self.verbose

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format: str, *args: Any) -> None:
                if verbose:
                    super().log_message(format, *args)

            def _send_bytes(
                self,
                status: int,
                body: bytes,
                content_type: str,
                *,
                send_body: bool,
                extra_headers: dict[str, str] | None = None,
            ) -> None:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                if extra_headers:
                    for key, value in extra_headers.items():
                        self.send_header(key, value)
                self.end_headers()
                if send_body and body:
                    try:
                        self.wfile.write(body)
                    except (BrokenPipeError, ConnectionResetError):
                        return

            def _serve(self, *, send_body: bool) -> None:
                raw_target_path = ""
                has_leading_double_slash = False
                raw_rl = getattr(self, "raw_requestline", None)
                if raw_rl:
                    rl_parts = raw_rl.decode("iso-8859-1", errors="replace").split()
                    if len(rl_parts) >= 2:
                        target = rl_parts[1]
                        if target.startswith("//"):
                            has_leading_double_slash = True
                        else:
                            raw_target_path = urllib.parse.urlsplit(target).path
                            has_leading_double_slash = raw_target_path.startswith("//")

                split_url = urllib.parse.urlsplit(self.path)
                raw_path = split_url.path
                decoded_path = urllib.parse.unquote(raw_path)
                decoded_twice = urllib.parse.unquote(decoded_path)
                for cand in (raw_path, decoded_path, decoded_twice):
                    if "\x00" in cand or "\\" in cand:
                        owner._record_request(self.command, decoded_path, 400)
                        self._send_bytes(
                            400,
                            b"Bad Request\n",
                            "text/plain; charset=utf-8",
                            send_body=send_body,
                        )
                        return

                # Check traversal segments on raw and decoded paths before prefix logic.
                if (
                    ".." in raw_path.split("/")
                    or ".." in decoded_path.split("/")
                    or ".." in decoded_twice.split("/")
                ):
                    owner._record_request(self.command, decoded_path, 403)
                    self._send_bytes(
                        403,
                        b"Forbidden\n",
                        "text/plain; charset=utf-8",
                        send_body=send_body,
                    )
                    return

                if subpath != "/":
                    if decoded_path == subpath_no_slash and not has_leading_double_slash:
                        loc = f"{subpath}?{split_url.query}" if split_url.query else subpath
                        owner._record_request(self.command, decoded_path, 301)
                        self._send_bytes(
                            301,
                            b"",
                            "text/plain; charset=utf-8",
                            send_body=send_body,
                            extra_headers={"Location": loc},
                        )
                        return
                    if not decoded_path.startswith(subpath):
                        owner._record_leak(self.command, decoded_path, 404)
                        owner._record_request(self.command, decoded_path, 404)
                        msg = f"Subpath leak blocked: {decoded_path} is outside {subpath}\n".encode(
                            "utf-8"
                        )
                        self._send_bytes(
                            404,
                            msg,
                            "text/plain; charset=utf-8",
                            send_body=send_body,
                        )
                        return
                    rel = decoded_path[len(subpath):]
                    if rel.startswith("/") or "//" in decoded_path or has_leading_double_slash:
                        owner._record_request(self.command, decoded_path, 404)
                        self._send_bytes(
                            404,
                            b"Not Found\n",
                            "text/plain; charset=utf-8",
                            send_body=send_body,
                        )
                        return
                else:
                    if "//" in decoded_path or has_leading_double_slash:
                        owner._record_request(self.command, decoded_path, 404)
                        self._send_bytes(
                            404,
                            b"Not Found\n",
                            "text/plain; charset=utf-8",
                            send_body=send_body,
                        )
                        return
                    rel = decoded_path.lstrip("/")

                if rel == "" or rel.endswith("/"):
                    rel = rel + "index.html"

                rel_parts = [p for p in rel.split("/") if p]
                if any(p == ".." for p in rel_parts):
                    owner._record_request(self.command, decoded_path, 403)
                    self._send_bytes(
                        403,
                        b"Forbidden\n",
                        "text/plain; charset=utf-8",
                        send_body=send_body,
                    )
                    return

                if any(_is_sensitive_segment(p) for p in rel_parts):
                    owner._record_request(self.command, decoded_path, 404)
                    self._send_bytes(
                        404,
                        b"Not Found\n",
                        "text/plain; charset=utf-8",
                        send_body=send_body,
                    )
                    return

                try:
                    candidate = (webroot / rel).resolve()
                except (OSError, ValueError):
                    owner._record_request(self.command, decoded_path, 404)
                    self._send_bytes(
                        404,
                        b"Not Found\n",
                        "text/plain; charset=utf-8",
                        send_body=send_body,
                    )
                    return

                if not candidate.is_relative_to(webroot) or not candidate.is_file():
                    owner._record_request(self.command, decoded_path, 404)
                    self._send_bytes(
                        404,
                        b"Not Found\n",
                        "text/plain; charset=utf-8",
                        send_body=send_body,
                    )
                    return

                # Also reject symlinks pointing outside webroot or to sensitive segments.
                rel_resolved_parts = candidate.relative_to(webroot).parts
                if any(_is_sensitive_segment(p) for p in rel_resolved_parts):
                    owner._record_request(self.command, decoded_path, 404)
                    self._send_bytes(
                        404,
                        b"Not Found\n",
                        "text/plain; charset=utf-8",
                        send_body=send_body,
                    )
                    return

                try:
                    data = candidate.read_bytes()
                except OSError:
                    owner._record_request(self.command, decoded_path, 500)
                    self._send_bytes(
                        500,
                        b"Internal Server Error\n",
                        "text/plain; charset=utf-8",
                        send_body=send_body,
                    )
                    return

                owner._record_request(self.command, decoded_path, 200)
                self._send_bytes(
                    200,
                    data,
                    _mime_for(candidate),
                    send_body=send_body,
                )

            def do_GET(self) -> None:
                self._serve(send_body=True)

            def do_HEAD(self) -> None:
                self._serve(send_body=False)

            def _reject_write(self) -> None:
                raw_path = urllib.parse.urlsplit(self.path).path
                owner._record_request(self.command, raw_path, 405)
                self._send_bytes(
                    405,
                    b"Method Not Allowed\n",
                    "text/plain; charset=utf-8",
                    send_body=True,
                    extra_headers={"Allow": "GET, HEAD"},
                )

            def do_POST(self) -> None:
                self._reject_write()

            def do_PUT(self) -> None:
                self._reject_write()

            def do_DELETE(self) -> None:
                self._reject_write()

            def do_OPTIONS(self) -> None:
                raw_path = urllib.parse.urlsplit(self.path).path
                owner._record_request(self.command, raw_path, 204)
                self._send_bytes(
                    204,
                    b"",
                    "text/plain; charset=utf-8",
                    send_body=False,
                    extra_headers={"Allow": "GET, HEAD"},
                )

            def do_PATCH(self) -> None:
                self._reject_write()

            def finish(self) -> None:
                try:
                    super().finish()
                except (BrokenPipeError, ConnectionResetError):
                    return

        return _Handler

    def start(self) -> StaticAppServer:
        if self._httpd is not None:
            return self
        handler_cls = self._build_handler()
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        httpd.daemon_threads = True
        httpd.allow_reuse_address = True
        self._httpd = httpd
        self.port = int(httpd.server_address[1])
        thread = threading.Thread(
            target=httpd.serve_forever,
            kwargs={"poll_interval": 0.1},
            daemon=True,
            name=f"spanish-latte-e2e-server-{self.port}",
        )
        self._thread = thread
        thread.start()
        return self

    def stop(self) -> None:
        httpd = self._httpd
        thread = self._thread
        self._httpd = None
        self._thread = None
        if httpd is not None:
            try:
                httpd.shutdown()
            finally:
                if thread is not None:
                    thread.join(timeout=5.0)
                httpd.server_close()

    def __enter__(self) -> StaticAppServer:
        return self.start()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.stop()
