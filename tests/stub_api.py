"""A local stand-in for the Zebracat public API, so every example runs in CI without a key or a charge.

It answers the calls the quickstarts make, with bodies shaped like the real API's (see tests/fixtures), and counts
each call so a test can prove that Generate was or was not requested.

    python tests/stub_api.py --port 8765 [--usd 1.50] [--balance 20.0]
"""

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

FIXTURES = Path(__file__).parent / "fixtures"
PREFIX = "/api/v1/public"
TASK_ID = "6f1c2d3e4a5b6c7d8e9f0a1b2c3d4e5f"
# The smallest bytes a player recognises as MP4: an ftyp box. The examples check for it after the download.
MP4_BYTES = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 64


def fixture(name):
    return json.loads((FIXTURES / name).read_text())


class StubState:
    def __init__(self, usd, credits, balance):
        self.usd = usd
        self.credits = credits
        self.balance = balance
        self.phase = None
        self.reads = 0
        self.calls = []
        self.lock = threading.Lock()

    def quote(self, basis):
        q = fixture("quote.json")
        q.update(
            usd=self.usd,
            credits=self.credits,
            basis=basis,
            available=self.balance,
            sufficient=self.usd is not None and float(self.usd) <= self.balance,
        )
        return q


def make_handler(state):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, status, body=None, headers=None):
            raw = b"" if body is None else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(raw)

        def _body(self):
            length = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(length) or b"{}") if length else {}

        def _authorised(self):
            if self.headers.get("X-API-KEY", "").startswith("sk-"):
                return True
            self._send(401, fixture("error_401.json"))
            return False

        def _record(self, method, path, body=None):
            with state.lock:
                state.calls.append({"method": method, "path": path, "body": body})

        def _task(self):
            view = fixture("task_view.json")
            view.update(task_id=TASK_ID, phase=state.phase)
            if state.phase == "planning":
                view.update(status="processing", poll_after_s=1)
            elif state.phase == "plan_ready":
                view.update(status="pending", poll_after_s=None)
            elif state.phase == "generating":
                view.update(status="processing", poll_after_s=1)
            elif state.phase == "completed":
                host = self.headers.get("Host")
                view.update(status="completed", poll_after_s=None, video_url=f"http://{host}/files/video.mp4")
            return view

        def _advance(self):
            # Each read moves a running video one step on, so a wait loop ends after one more poll.
            with state.lock:
                state.reads += 1
                if state.phase == "planning" and state.reads >= 2:
                    state.phase = "plan_ready"
                elif state.phase == "generating" and state.reads >= 2:
                    state.phase = "completed"

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/__calls":
                return self._send(200, state.calls)
            if path == "/files/video.mp4":
                self._record("GET", path)
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(len(MP4_BYTES)))
                self.end_headers()
                self.wfile.write(MP4_BYTES)
                return None
            self._record("GET", path)
            if not self._authorised():
                return None
            task = f"{PREFIX}/videos/{TASK_ID}"
            if path == f"{PREFIX}/account":
                account = fixture("account.json")
                account["api_dollar_balance"] = str(state.balance)
                return self._send(200, account)
            if path == task:
                self._advance()
                return self._send(200, self._task())
            if path == f"{task}/plan":
                return self._send(200, fixture("plan.json"))
            if path == f"{task}/quote":
                return self._send(200, state.quote("plan"))
            if path == f"{task}/download":
                if state.phase != "completed":
                    return self._send(409, fixture("error_409.json"))
                host = self.headers.get("Host")
                return self._send(
                    302, {"url": f"http://{host}/files/video.mp4"}, {"Location": f"http://{host}/files/video.mp4"}
                )
            return self._send(404, fixture("error_404.json"))

        def do_POST(self):
            path = urlsplit(self.path).path
            body = self._body()
            self._record("POST", path, body)
            if not self._authorised():
                return None
            if path == f"{PREFIX}/videos":
                if body.get("dry_run"):
                    dry = fixture("dry_run.json")
                    dry["quote"] = state.quote("estimate")
                    return self._send(200, dry)
                with state.lock:
                    state.phase, state.reads = "planning", 0
                return self._send(202, {**self._task(), "status": "pending"})
            if path == f"{PREFIX}/videos/{TASK_ID}/generate":
                if body.get("dry_run"):
                    dry = fixture("dry_run.json")
                    dry["quote"] = state.quote("plan")
                    return self._send(200, dry)
                if not state.quote("plan")["sufficient"]:
                    return self._send(402, fixture("error_402.json"))
                with state.lock:
                    state.phase, state.reads = "generating", 0
                return self._send(202, self._task())
            return self._send(404, fixture("error_404.json"))

    return Handler


def serve(port=0, usd="1.50", credits=150, balance=20.0):
    """Start the stub on a background thread; returns (server, state). port=0 picks a free port."""
    state = StubState(usd, credits, balance)
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(state))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--usd", default="1.50")
    parser.add_argument("--credits", type=float, default=150)
    parser.add_argument("--balance", type=float, default=20.0)
    args = parser.parse_args()
    srv, _ = serve(args.port, args.usd, args.credits, args.balance)
    print(f"Stub Zebracat API on http://127.0.0.1:{srv.server_address[1]}")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()
