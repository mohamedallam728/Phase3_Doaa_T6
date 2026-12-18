"""HTTP plumbing (standard library only): serves the JSON API under /api and the
static single-page frontend from campus_parking/web/static."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from campus_parking.cli import DEFAULT_DB, build_app
from campus_parking.web.api import Api

STATIC_ROOT = (Path(__file__).parent / "static").resolve()
MAX_BODY_BYTES = 64 * 1024
MIME = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
        ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml",
        ".png": "image/png", ".ico": "image/x-icon", ".json": "application/json"}
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'",
}


class Handler(BaseHTTPRequestHandler):
    api: Api = None
    verbose = False
    server_version = "CampusParking"

    def log_message(self, fmt, *args):
        if self.verbose:
            super().log_message(fmt, *args)

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    # ---- routing ----------------------------------------------------------
    def _handle(self, method):
        url = urlsplit(self.path)
        if url.path.startswith("/api/"):
            self._api(method, url)
        elif method == "GET":
            self._static(url.path)
        else:
            self._json(405, {"error": "Method not allowed.", "kind": "HttpError"})

    def _api(self, method, url):
        body = None
        if method == "POST":
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if length < 0 or length > MAX_BODY_BYTES:
                self.close_connection = True
                return self._json(413, {"error": "Request body too large.", "kind": "HttpError"})
            raw = self.rfile.read(length) if length else b""
            try:
                body = json.loads(raw.decode("utf-8")) if raw.strip() else {}
            except (ValueError, UnicodeDecodeError):
                return self._json(400, {"error": "Body is not valid JSON.", "kind": "ValidationError"})
        auth = self.headers.get("Authorization", "")
        token = auth[7:].strip() if auth.startswith("Bearer ") else ""
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            status, payload = self.api.dispatch(method, url.path[len("/api"):], query, body, token)
        except Exception as exc:        # unexpected fault: never leak a traceback to the client
            self.log_error("API error on %s %s: %r", method, url.path, exc)
            status, payload = 500, {"error": "Internal server error.", "kind": "ServerError"}
        self._json(status, payload)

    def _static(self, path):
        relative = "index.html" if path in ("", "/") else path.lstrip("/")
        target = (STATIC_ROOT / relative).resolve()
        if STATIC_ROOT not in target.parents or not target.is_file():
            return self._send(404, b"Not found", "text/plain; charset=utf-8")
        self._send(200, target.read_bytes(),
                   MIME.get(target.suffix.lower(), "application/octet-stream"))

    # ---- responses --------------------------------------------------------
    def _json(self, status, payload):
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")

    def _send(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)


def make_server(app, host="127.0.0.1", port=8000, verbose=False) -> ThreadingHTTPServer:
    handler = type("BoundHandler", (Handler,), {"api": Api(app), "verbose": verbose})
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m campus_parking.web",
                                     description="Smart Campus Parking web interface")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default=None, help="JSON data file (default: the CLI's data file)")
    parser.add_argument("--demo", action="store_true",
                        help="start from a freshly built demo data set (campus_parking_demo.json)")
    parser.add_argument("--verbose", action="store_true", help="log every request")
    args = parser.parse_args(argv)
    if args.demo:
        from campus_parking.demo_data import DEMO_DB, DEMO_GUIDE, build_demo
        db_path = Path(args.db) if args.db else DEMO_DB
        build_demo(db_path)
        print(DEMO_GUIDE)
    else:
        db_path = Path(args.db) if args.db else DEFAULT_DB
    server = make_server(build_app(db_path), args.host, args.port, args.verbose)
    print(f"Smart Campus Parking running at http://{args.host}:{server.server_address[1]}  (Ctrl+C to stop)",
          flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
