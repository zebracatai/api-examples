"""Runs mcp/list_tools.py against the stub's MCP endpoint, and sends signed, forged, stale and repeated events to both
webhook receivers. Nothing here reaches Zebracat."""

import hashlib
import hmac
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from stub_api import serve

ROOT = Path(__file__).resolve().parent.parent
SECRET = "whsec-test-secret"
RECEIVERS = {
    "python": [sys.executable, str(ROOT / "webhooks/python/receiver.py")],
    "javascript": ["node", str(ROOT / "webhooks/javascript/receiver.mjs")],
}


def test_list_tools_marks_the_tools_that_spend():
    server, state = serve()
    try:
        env = {
            **os.environ,
            "ZEBRACAT_API_KEY": "sk-test",
            "ZEBRACAT_MCP_URL": f"http://127.0.0.1:{server.server_address[1]}/mcp",
        }
        done = subprocess.run(
            [sys.executable, str(ROOT / "mcp/list_tools.py")], env=env, capture_output=True, text=True, timeout=60
        )
    finally:
        server.shutdown()
    assert done.returncode == 0, done.stderr
    assert "- plan_video: Write a video script\n" in done.stdout
    assert "- generate_video: Generate the video  (asks first: can spend, post or cancel)" in done.stdout
    assert [c["body"]["method"] for c in state.calls] == ["initialize", "notifications/initialized", "tools/list"]


def test_list_tools_without_a_key_says_where_to_get_one():
    env = {k: v for k, v in os.environ.items() if k != "ZEBRACAT_API_KEY"}
    done = subprocess.run([sys.executable, str(ROOT / "mcp/list_tools.py")], env=env, capture_output=True, text=True)
    assert done.returncode == 1
    assert "studio.zebracat.ai/developers" in done.stderr


@pytest.fixture(params=sorted(RECEIVERS))
def receiver(request):
    command = RECEIVERS[request.param]
    if shutil.which(command[0]) is None:
        if os.environ.get("REQUIRE_ALL_EXAMPLES") == "1":
            pytest.fail(f"{command[0]} is not installed")
        pytest.skip(f"{command[0]} is not installed")
    process = subprocess.Popen(
        [*command, "--port", "0"],
        env={**os.environ, "ZEBRACAT_WEBHOOK_SECRET": SECRET},
        stdout=subprocess.PIPE,
        text=True,
    )
    first = process.stdout.readline()
    url = first.split()[-1]
    yield url, process
    process.terminate()
    process.wait(timeout=10)


def deliver(url, body, delivery_id="d-1", timestamp=None, secret=SECRET):
    raw = json.dumps(body).encode()
    timestamp = str(int(time.time()) if timestamp is None else timestamp)
    signature = hmac.new(secret.encode(), f"{delivery_id}.{timestamp}.".encode() + raw, hashlib.sha256).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Event": body["event"],
        "X-Webhook-Id": delivery_id,
        "X-Webhook-Timestamp": timestamp,
        "X-Webhook-Signature-Timestamped": signature,
    }
    try:
        with urllib.request.urlopen(urllib.request.Request(url, raw, headers, method="POST"), timeout=10) as answer:
            return answer.status
    except urllib.error.HTTPError as error:
        return error.code


COMPLETED = {
    "event": "video.completed",
    "data": {"task_id": "9f1c", "phase": "completed", "video_url": "https://x/v.mp4"},
}


def test_a_signed_event_is_taken_once(receiver):
    url, process = receiver
    assert deliver(url, COMPLETED, delivery_id="d-1") == 200
    assert deliver(url, COMPLETED, delivery_id="d-1") == 200  # a retry: acknowledged, not handled again
    process.terminate()
    printed = [json.loads(line) for line in process.stdout.read().splitlines() if line.strip()]
    assert [(p["event"], p["task_id"]) for p in printed] == [("video.completed", "9f1c")]


@pytest.mark.parametrize(
    "change",
    [
        {"secret": "whsec-someone-else"},
        {"timestamp": int(time.time()) - 3600},
    ],
    ids=["wrong secret", "an hour old"],
)
def test_a_forged_or_stale_event_is_refused(receiver, change):
    url, _ = receiver
    assert deliver(url, COMPLETED, **change) == 401
