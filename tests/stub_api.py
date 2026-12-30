"""A local stand-in for the Zebracat public API, so every example runs in CI without a key or a charge.

It answers the calls the quickstarts make, with bodies shaped like the real API's (see tests/fixtures), and counts
each call so a test can prove that Generate was or was not requested. Like the real API, a repeated Idempotency-Key on
POST /videos answers the first task again. POST /mcp answers initialize and tools/list like the MCP server, with two
tools.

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
MCP_TOOLS = [
    {
        "name": "plan_video",
        "title": "Write a video script",
        "description": "Plans a video from a brief. Free.",
        "annotations": {"readOnlyHint": False, "destructiveHint": False},
    },
    {
        "name": "generate_video",
        "title": "Generate the video",
        "description": "Generates a planned video. Spends credits.",
        "annotations": {"readOnlyHint": False, "destructiveHint": True},
    },
]
# The shortest and longest clip of each model. As JSON rows with a "key" field, gitleaks takes the names for API keys.
CLIP_SECONDS = {
    "kling-video-3-pro": [3, 15],
    "seedance-2.0": [5, 10],
    "happyhorse-1.0": [3, 15],
    "seedance-2.0-fast": [5, 10],
    "grok-imagine-1.5": [1, 15],
    "gemini-omni-flash-1.1": [3, 10],
    "kling-video-3-standard": [3, 15],
    "seedance-2.0-mini": [4, 15],
    "happyhorse-1.1": [3, 15],
    "flux-3-video": [5, 20],
    "seedance-2.5": [4, 30],
    "minimax-h3-max": [5, 15],
    "minimax-h3-max-turbo": [5, 15],
    "happy-wan": [2, 45],
    "muse-video-2": [4, 30],
}
IMAGE_MODELS = {"nano-banana-2-lite": False, "flux-2-klein": True}  # model -> the plan includes it
MEDIA_ROUTES = {
    f"{PREFIX}/clips/generate": "clip",
    f"{PREFIX}/images/generate": "image",
    f"{PREFIX}/voices/design": "voice_design",
    f"{PREFIX}/audio/music": "music",
    f"{PREFIX}/audio/sound-effects": "sound_effect",
}
ACCOUNT_TOKEN = "stub-account-token"
# The smallest bytes a player recognises as MP4: an ftyp box. The examples check for it after the download.
MP4_BYTES = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 64


def fixture(name):
    return json.loads((FIXTURES / name).read_text())


class StubState:
    def __init__(self, usd, credits, balance):
        self.usd = usd
        self.credits = credits
        self.balance = balance
        self.account = False  # True once a request came with an account token instead of a key
        self.tasks = {}  # task_id -> {"phase", "reads"}
        self.keys = {}  # Idempotency-Key -> task_id
        self.media = {}  # media_id -> kind
        self.media_ends = "done"  # or "failed"
        self.calls = []
        self.lock = threading.Lock()

    @property
    def phase(self):
        """The first task's phase; the quickstart tests make one task."""
        return self.tasks.get(TASK_ID, {}).get("phase")

    def new_task(self, key):
        with self.lock:
            if key and key in self.keys:
                return self.keys[key], True
            task_id = TASK_ID if not self.tasks else f"{len(self.tasks):032x}"
            self.tasks[task_id] = {"phase": "planning", "reads": 0}
            if key:
                self.keys[key] = task_id
            return task_id, False

    def quote(self, basis):
        q = fixture("quote.json")
        q.update(
            usd=self.usd,
            credits=self.credits,
            basis=basis,
            available=self.balance,
            sufficient=self.usd is not None and float(self.usd) <= self.balance,
        )
        if self.account:
            q.update(pool="account", usd=None, available=2000, sufficient=True)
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
            if self.headers.get("Authorization") == f"Bearer {ACCOUNT_TOKEN}":
                state.account = True
                return True
            self._send(401, fixture("error_401.json"))
            return False

        def _record(self, method, path, body=None):
            with state.lock:
                state.calls.append({"method": method, "path": path, "body": body})

        def _task(self, task_id):
            phase = state.tasks[task_id]["phase"]
            view = fixture("task_view.json")
            view.update(task_id=task_id, phase=phase)
            if phase == "planning":
                view.update(status="processing", poll_after_s=1)
            elif phase == "plan_ready":
                view.update(status="pending", poll_after_s=None)
            elif phase == "generating":
                view.update(status="processing", poll_after_s=1)
            elif phase == "completed":
                host = self.headers.get("Host")
                view.update(status="completed", poll_after_s=None, video_url=f"http://{host}/files/video.mp4")
            return view

        def _advance(self, task_id):
            # Each read moves a running video one step on, so a wait loop ends after one more poll.
            with state.lock:
                task = state.tasks[task_id]
                task["reads"] += 1
                if task["phase"] == "planning" and task["reads"] >= 2:
                    task["phase"] = "plan_ready"
                elif task["phase"] == "generating" and task["reads"] >= 2:
                    task["phase"] = "completed"

        def _video_route(self, path):
            """(task_id, sub-path) for /videos/{task_id}[/sub] of a known task, else (None, None)."""
            head = f"{PREFIX}/videos/"
            if not path.startswith(head):
                return None, None
            task_id, _, sub = path[len(head) :].partition("/")
            return (task_id, sub) if task_id in state.tasks else (None, None)

        def _media(self, media_id, status):
            """A media job as GET /media/{media_id} answers it; a voice design ends in candidates, not one url."""
            kind = state.media[media_id]
            url = f"http://{self.headers.get('Host')}/files/video.mp4"
            result = {"candidates": [{"audio_url": url}] * 3} if kind == "voice_design" else {"url": url}
            return {
                "media_id": media_id,
                "kind": kind,
                "status": status,
                "result": result if status == "done" else None,
                "error": {"code": "failed", "message": "The model refused the prompt."} if status == "failed" else None,
            }

        def _mcp(self, message):
            method = message.get("method")
            if method == "initialize":
                result = {"protocolVersion": "2025-11-25", "serverInfo": {"name": "zebracat", "version": "stub"}}
                headers = {"Mcp-Session-Id": "stub-session"}
            elif method == "notifications/initialized":
                return self._send(202)
            elif method == "tools/list" and self.headers.get("Mcp-Session-Id") == "stub-session":
                result, headers = {"tools": MCP_TOOLS}, {}
            else:
                error = {"code": -32600, "message": "Send initialize first, then the Mcp-Session-Id it answers."}
                return self._send(400, {"jsonrpc": "2.0", "id": message.get("id"), "error": error})
            return self._send(200, {"jsonrpc": "2.0", "id": message.get("id"), "result": result}, headers)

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
            if path == "/docs/guides/models.md":
                raw = (FIXTURES / "models.md").read_bytes()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return None
            if not self._authorised():
                return None
            if path == f"{PREFIX}/media/models":
                images = [{"key": model, "selectable": included} for model, included in IMAGE_MODELS.items()]
                clips = [{"key": m, "seconds": s, "selectable": True} for m, s in CLIP_SECONDS.items()]
                return self._send(200, {"image": {"models": images}, "clip": {"models": clips}})
            media_id = path.removeprefix(f"{PREFIX}/media/")
            if media_id in state.media:
                return self._send(200, self._media(media_id, state.media_ends))
            if path == f"{PREFIX}/account":
                account = fixture("account.json")
                account["api_dollar_balance"] = str(state.balance)
                return self._send(200, account)
            task_id, sub = self._video_route(path)
            if task_id and sub == "":
                self._advance(task_id)
                return self._send(200, self._task(task_id))
            if task_id and sub == "plan":
                return self._send(200, {**fixture("plan.json"), "task_id": task_id})
            if task_id and sub == "quote":
                return self._send(200, state.quote("plan"))
            if task_id and sub == "download":
                if state.tasks[task_id]["phase"] != "completed":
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
            if path == "/mcp":
                return self._mcp(body)
            if path in MEDIA_ROUTES:
                if body.get("dry_run"):
                    return self._send(200, {"dry_run": True, "valid": True, "quote": state.quote("estimate")})
                with state.lock:
                    media_id = state.keys.setdefault(self.headers["Idempotency-Key"], f"{len(state.media):032x}")
                    state.media[media_id] = MEDIA_ROUTES[path]
                return self._send(202, self._media(media_id, "queued"))
            if path == f"{PREFIX}/videos":
                if body.get("dry_run"):
                    dry = fixture("dry_run.json")
                    dry["quote"] = state.quote("estimate")
                    return self._send(200, dry)
                task_id, replay = state.new_task(self.headers.get("Idempotency-Key"))
                answer = {**self._task(task_id), "status": "pending"}
                if replay:
                    answer["idempotent"] = True
                return self._send(202, answer)
            task_id, sub = self._video_route(path)
            if task_id and sub == "generate":
                if body.get("dry_run"):
                    dry = fixture("dry_run.json")
                    dry["quote"] = state.quote("plan")
                    return self._send(200, dry)
                if not state.quote("plan")["sufficient"]:
                    return self._send(402, fixture("error_402.json"))
                with state.lock:
                    task = state.tasks[task_id]
                    if task["phase"] == "plan_ready":
                        task["phase"], task["reads"] = "generating", 0
                return self._send(202, self._task(task_id))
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
