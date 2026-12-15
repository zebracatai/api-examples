"""Receives Zebracat webhook events, checks that each one really comes from Zebracat, and prints it.

    export ZEBRACAT_WEBHOOK_SECRET=whsec-...   # from POST /webhooks, or webhook_secret from POST /videos
    python receiver.py --port 8000

Answers 200 to a signed, fresh event (and to one it already handled, so Zebracat stops retrying it) and 401 to
anything else. Standard library only; put it behind your own HTTPS address.
"""

import argparse
import hashlib
import hmac
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOLERANCE_S = 300  # refuse a delivery signed more than five minutes ago, so a captured one cannot be replayed later


def is_from_zebracat(raw_body, headers, secret, now=None):
    """True when X-Webhook-Signature-Timestamped is the HMAC-SHA256 of "{id}.{timestamp}.{body}" and is fresh."""
    delivery_id = headers.get("X-Webhook-Id", "")
    timestamp = headers.get("X-Webhook-Timestamp", "")
    signature = headers.get("X-Webhook-Signature-Timestamped", "")
    if not (delivery_id and timestamp.isdigit() and signature):
        return False
    signed = f"{delivery_id}.{timestamp}.".encode() + raw_body
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    fresh = abs((now or time.time()) - int(timestamp)) <= TOLERANCE_S
    return fresh and hmac.compare_digest(expected, signature)


def make_handler(secret):
    seen = set()  # delivery ids already handled; use your database in production

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _answer(self, status):
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if not is_from_zebracat(raw, self.headers, secret):
                return self._answer(401)
            delivery_id = self.headers["X-Webhook-Id"]
            if delivery_id in seen:
                return self._answer(200)
            seen.add(delivery_id)
            event = json.loads(raw)
            # Answer within 10 seconds; do slow work (downloading the video) after this.
            self._answer(200)
            data = event.get("data", {})
            print(json.dumps({"event": event.get("event"), "task_id": data.get("task_id"), "data": data}), flush=True)

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Receive Zebracat webhook events.")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    secret = os.environ.get("ZEBRACAT_WEBHOOK_SECRET")
    if not secret:
        print("Set ZEBRACAT_WEBHOOK_SECRET to the webhook's secret (whsec-...).", file=sys.stderr)
        return 1
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(secret))
    print(f"Listening on http://127.0.0.1:{server.server_address[1]}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
