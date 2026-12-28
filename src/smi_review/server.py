"""Loopback HTTP boundary for the trusted local review application."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from smi_ingestion.evidence import EvidenceError

from .app import ReviewApp
from .http import Response
from .api import is_api_target
from .views import request_error
from .configuration import ConfigurationError, compose
from .configuration.entrypoints import PilotArgumentParser, effective_config


class ReviewServer(ThreadingHTTPServer):
    """A loopback server with a single configured local reviewer."""

    daemon_threads = True

    def __init__(self, app: ReviewApp, port: int):
        self.app = app
        super().__init__(("127.0.0.1", port), ReviewHandler)
        self.url = f"http://127.0.0.1:{self.server_port}"


class ReviewHandler(BaseHTTPRequestHandler):
    """Enforce local Host, same-origin writes, bounded forms and no-store responses."""

    server: ReviewServer
    server_version = "SMIReview"

    def log_message(self, format, *args):
        # Form data and record URLs stay out of the local console log.
        pass

    def _send(self, response: Response):
        self.send_response(response.status)
        self.send_header("Content-Type", response.content_type)
        self.send_header("Content-Length", str(len(response.body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; script-src 'self'; "
                         "form-action 'self'; frame-ancestors 'none'; base-uri 'none'; connect-src 'self'")
        self.send_header("X-Content-Type-Options", "nosniff")
        # Keep form POST origins intact while withholding referrers from external sites.
        self.send_header("Referrer-Policy", "same-origin")
        if response.location:
            self.send_header("Location", response.location)
        self.end_headers()
        self.wfile.write(response.body)

    def _reject(self, status: int, message: str):
        if is_api_target(self.path):
            self._send(self.server.app.api.reject(status, method=self.command, target=self.path))
            return
        content = request_error(message, self.server.url)
        self._send(self.server.app.page("Request unavailable", content, status))

    def _allowed(self) -> bool:
        hosts = self.headers.get_all("Host", [])
        allowed_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        if len(hosts) != 1 or hosts[0] not in allowed_hosts:
            self._reject(403, "Use the local review address")
            return False
        if self.command == "POST" and (self.headers.get_all("Origin", []) != ["http://" + hosts[0]]
                                       or self.headers.get("Sec-Fetch-Site") == "cross-site"):
            self._reject(403, "Reopen the local review form before saving")
            return False
        return True

    def do_GET(self):
        if self._allowed():
            self._send(self.server.app.handle("GET", self.path))

    def do_POST(self):
        if not self._allowed():
            return
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if len(lengths) != 1 or self.headers.get("Transfer-Encoding"):
                raise ValueError("invalid length")
            length = int(lengths[0])
            if not 0 < length <= 1_048_576:
                self._reject(413, "The form is too large or empty")
                return
            api = is_api_target(self.path)
            types = self.headers.get_all('Content-Type', [])
            expected_type = 'application/json' if api else 'application/x-www-form-urlencoded'
            if len(types) != 1 or types[0].split(';', 1)[0].strip() != expected_type:
                self._reject(415, "Submit the browser form")
                return
            self.connection.settimeout(10)
            payload = self.rfile.read(length)
            if len(payload) != length:
                raise ValueError("incomplete form")
            if api:
                self._send(self.server.app.api.handle('POST', self.path, body=payload,
                    csrf_tokens=self.headers.get_all('X-CSRF-Token', [])))
                return
            form = parse_qs(payload.decode("utf-8"), keep_blank_values=True, max_num_fields=5000, errors="strict")
        except (ValueError, UnicodeError, TimeoutError):
            self._reject(400, "The form could not be read")
            return
        self._send(self.server.app.handle("POST", self.path, form))


def make_server(app: ReviewApp, port: int = 8765) -> ReviewServer:
    """Create a loopback-only server; port zero allocates a test/demo port."""
    return ReviewServer(app, port)


def main(argv: list[str] | None = None) -> int:
    """Serve existing local persistence; setup/import remain explicit operator actions."""
    parser = PilotArgumentParser(prog="smi-review")
    parser.add_argument("--config", type=Path, help="Validated pilot TOML; explicit flags override its corresponding fields")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--actor", default="local-marketer")
    parser.add_argument("--dsn", default=os.environ.get("SMI_DATABASE_URL", "postgresql://smi:local_only_change_me@127.0.0.1:6543/smi"))
    parser.add_argument("--schema", default=os.environ.get("SMI_DATABASE_SCHEMA"))
    parser.add_argument("--offline-manifest", type=Path, help="Configure a fixture or explicitly enabled live keyword task route")
    parser.add_argument("--enable-live-discovery", action=argparse.BooleanOptionalAction, default=False, help="Enable review/admission for the configured live keyword route; execution needs separate source/operation/credential/cost gates")
    parser.add_argument("--schedule-operator", action=argparse.BooleanOptionalAction, default=False, help="Grant the named local human the schedule operator role for the D1 commands POST /api/v1/schedules/configuration, /api/v1/schedules/activation and /api/v1/schedules/tick")
    parser.add_argument('--recent-x-fixture', type=Path, help='Configure the bounded offline recent-X JSON route')
    parser.add_argument('--monitoring-volume-threshold', help='JSON object with minimum_baseline_posts, minimum_increase_posts and minimum_ratio; explicit sample signal thresholds')
    parser.add_argument('--monitoring-operator', action=argparse.BooleanOptionalAction, default=False, help='Grant the named human topic configuration and offline poll authority')
    parser.add_argument('--spending-operator', action=argparse.BooleanOptionalAction, default=False, help='Grant the named human the S1 scope selection POST /api/v1/spending/scopes')
    parser.add_argument('--notification-operator', action=argparse.BooleanOptionalAction, default=False, help='Grant the named human the email channel commands: activate, disable and send again')
    parser.add_argument("--offline-route-version", default="offline-fixture-v1")
    args = parser.parse_args(argv)
    try:
        config, dsn = effective_config(args)
        app = compose(config, dsn=dsn).app
        with make_server(app, config.port) as server:
            print(f"Local campaign review: {server.url} · reviewer: {app.actor.actor_id}", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except ConfigurationError as error:
        print(f'Could not start local review. {error}')
        return 1
    except (OSError, ValueError, EvidenceError):
        print("Could not start local review. Check the port and reviewer name.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
