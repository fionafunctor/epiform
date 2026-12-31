"""A read-only web server for one study directory, on this machine only.

It serves the built page and, under ``/api/``, the study's files as they
are. It writes nothing and accepts no requests other than ``GET``.
"""

import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from epiform.dashboard.files import read_stage_file, run_names, stage_files, verdict
from epiform.dashboard.graph import run_graph
from epiform.dashboard.operations import run_operations

NOT_BUILT = """<!doctype html><meta charset="utf-8"><title>Epiform dashboard</title>
<p>The dashboard's page has not been built. In the repository's
<code>dashboard/</code> folder run <code>npm ci</code> and then
<code>npm run build</code>, and start <code>epiform dashboard</code> again.</p>
<p>The study's files are served under <a href="/api/study">/api/study</a> either way.</p>
"""


def study_summary(study_dir: Path) -> dict[str, object]:
    """Describe a study's runs and their files, ready to send as JSON.

    Parameters
    ----------
    study_dir : Path
        The study directory.

    Returns
    -------
    dict
        ``{"study_dir": "<path>", "runs": [...]}``. Each run is
        ``{"name": "a1-good", "verdict": "certified" or None, "files": [...]}``
        and each file has the fields of ``StageFile``, with ``path`` as text
        or ``None``.
    """
    runs: list[dict[str, object]] = []
    for name in run_names(study_dir):
        files = [
            {"key": file.key, "title": file.title, "written_by": file.written_by,
             "path": None if file.path is None else file.path.as_posix(),
             "exists": file.exists, "note": file.note}
            for file in stage_files(study_dir, name)
        ]
        runs.append({"name": name, "verdict": verdict(study_dir, name), "files": files})
    return {"study_dir": str(study_dir.resolve()), "runs": runs}


def _handler(study_dir: Path, assets: Path) -> type[BaseHTTPRequestHandler]:
    """Make the request handler for one study directory and one built page."""

    class Handler(BaseHTTPRequestHandler):
        """Answers ``GET`` requests for the page and for the study's files."""

        def log_message(self, format: str, *args: object) -> None:
            """Stay quiet: the terminal shows only the address."""

        def _send(self, status: HTTPStatus, kind: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            """Answer one request."""
            text_kind = "text/plain; charset=utf-8"
            parts = [unquote(part) for part in urlsplit(self.path).path.split("/") if part]
            if parts == ["api", "study"]:
                body = json.dumps(study_summary(study_dir), ensure_ascii=False).encode("utf-8")
                self._send(HTTPStatus.OK, "application/json; charset=utf-8", body)
            elif len(parts) == 5 and parts[:2] == ["api", "runs"] and parts[3] == "files":
                text = read_stage_file(study_dir, parts[2], parts[4])
                if text is None:
                    self._send(HTTPStatus.NOT_FOUND, text_kind, b"no such file")
                else:
                    self._send(HTTPStatus.OK, text_kind, text.encode("utf-8"))
            elif len(parts) == 4 and parts[:2] == ["api", "runs"] and parts[3] == "operations":
                described = run_operations(study_dir, parts[2])
                if described is None:
                    self._send(HTTPStatus.NOT_FOUND, text_kind, b"no such run")
                else:
                    body = json.dumps(described, ensure_ascii=False).encode("utf-8")
                    self._send(HTTPStatus.OK, "application/json; charset=utf-8", body)
            elif len(parts) == 4 and parts[:2] == ["api", "runs"] and parts[3] == "graph":
                drawn = run_graph(study_dir, parts[2])
                if drawn is None:
                    self._send(HTTPStatus.NOT_FOUND, text_kind, b"no such run")
                else:
                    body = json.dumps(drawn, ensure_ascii=False).encode("utf-8")
                    self._send(HTTPStatus.OK, "application/json; charset=utf-8", body)
            elif parts[:1] == ["api"]:
                self._send(HTTPStatus.NOT_FOUND, text_kind, b"no such address")
            else:
                self._page(parts)

        def _page(self, parts: list[str]) -> None:
            """Send a file of the built page, or the page itself for any other address."""
            root = assets.resolve()
            if not (root / "index.html").is_file():
                self._send(HTTPStatus.OK, "text/html; charset=utf-8", NOT_BUILT.encode("utf-8"))
                return
            wanted = root.joinpath(*parts).resolve()
            if not wanted.is_file() or not wanted.is_relative_to(root):
                wanted = root / "index.html"
            kind = mimetypes.guess_type(wanted.name)[0] or "application/octet-stream"
            self._send(HTTPStatus.OK, kind, wanted.read_bytes())

    return Handler


def serve(study_dir: Path, assets: Path, port: int) -> ThreadingHTTPServer:
    """Make the dashboard's server, bound to this machine only.

    Parameters
    ----------
    study_dir : Path
        The study directory to show.
    assets : Path
        The folder holding the built page (``index.html`` and its files).
        If it holds none, a short page says how to build it.
    port : int
        The port to listen on, for example ``8765``; ``0`` picks a free one.

    Returns
    -------
    http.server.ThreadingHTTPServer
        The server, listening on ``127.0.0.1`` and not yet serving. Call its
        ``serve_forever()``; its ``server_address`` gives the port in use.
    """
    return ThreadingHTTPServer(("127.0.0.1", port), _handler(study_dir, assets))
