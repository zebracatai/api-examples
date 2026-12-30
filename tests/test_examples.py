"""Runs every quickstart against the stub API and checks what it printed, its exit code and whether it asked to
Generate. Nothing here reaches the real API.

An example whose tool is missing (node_modules not installed, no zebracat binary) is skipped locally; CI installs
all of them, and sets REQUIRE_ALL_EXAMPLES=1 so a skip there fails instead.
"""

import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

from stub_api import ACCOUNT_TOKEN, TASK_ID, serve

ROOT = Path(__file__).resolve().parent.parent


def _cli_bin():
    return os.environ.get("ZEBRACAT_BIN") or shutil.which("zebracat")


EXAMPLES = {
    "python": (ROOT / "python/quickstart", [sys.executable, "quickstart.py"], lambda: True),
    "javascript": (
        ROOT / "javascript/quickstart",
        ["node", "quickstart.mjs"],
        lambda: (ROOT / "javascript/quickstart/node_modules/@zebracat/sdk").exists(),
    ),
    "curl": (ROOT / "curl/quickstart", ["bash", "quickstart.sh"], lambda: shutil.which("jq") is not None),
    "cli": (
        ROOT / "cli/quickstart",
        ["bash", "quickstart.sh"],
        lambda: shutil.which("jq") is not None and _cli_bin() is not None,
    ),
}


@pytest.fixture(params=sorted(EXAMPLES))
def example(request):
    folder, command, available = EXAMPLES[request.param]
    if not available():
        if os.environ.get("REQUIRE_ALL_EXAMPLES") == "1":
            pytest.fail(f"{request.param} example cannot run: its tool is not installed")
        pytest.skip(f"{request.param} example: tool not installed")
    return folder, command


def run(example, stub, tmp_path, *args, key="sk-test"):
    folder, command = example
    server, _ = stub
    env = {
        **os.environ,
        "ZEBRACAT_API_KEY": key,
        "ZEBRACAT_BASE_URL": f"http://127.0.0.1:{server.server_address[1]}",
        "ZEBRACAT_NO_UPDATE_CHECK": "1",
        "HOME": str(tmp_path),
    }
    if key is None:
        del env["ZEBRACAT_API_KEY"]
    if _cli_bin():
        env["ZEBRACAT_BIN"] = _cli_bin()
    return subprocess.run(
        [*command, *args], cwd=folder, env=env, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL
    )


def generate_calls(stub):
    server, _ = stub
    with urllib.request.urlopen(f"http://127.0.0.1:{server.server_address[1]}/__calls") as answer:
        calls = json.load(answer)
    return [c for c in calls if c["method"] == "POST" and c["path"].endswith("/generate")]


@pytest.fixture
def stub(request):
    usd, balance = getattr(request, "param", ("1.50", 20.0))
    server, state = serve(usd=usd, balance=balance)
    yield server, state
    server.shutdown()


def test_estimate_creates_nothing(example, stub, tmp_path):
    done = run(example, stub, tmp_path, "Three morning habits", "--estimate")
    assert done.returncode == 0, done.stderr
    assert "Estimate: $1.50 (150 credits, estimate)" in done.stdout
    assert "Nothing was created or spent." in done.stdout
    assert stub[1].phase is None


def test_plan_shows_price_and_spends_nothing(example, stub, tmp_path):
    done = run(example, stub, tmp_path, "Three morning habits")
    assert done.returncode == 0, done.stderr
    assert "Price: $1.50 (150 credits, plan)" in done.stdout
    assert f"--task-id {TASK_ID} --max-usd" in done.stdout
    assert generate_calls(stub) == []


def test_blog_url_is_sent_as_url_input(example, stub, tmp_path):
    done = run(example, stub, tmp_path, "--url", "https://example.com/blog/post")
    assert done.returncode == 0, done.stderr
    created = [c for c in stub[1].calls if c["method"] == "POST" and c["path"].endswith("/videos")]
    assert created[0]["body"]["brief"] == "https://example.com/blog/post"
    assert created[0]["body"]["input_kind"] == "url"
    assert created[0]["body"]["auto_generate"] is False


def test_over_the_limit_does_not_generate(example, stub, tmp_path):
    run(example, stub, tmp_path, "Three morning habits")
    done = run(example, stub, tmp_path, "--task-id", TASK_ID, "--max-usd", "1.00")
    assert done.returncode == 2, done.stdout + done.stderr
    assert "over your limit" in done.stdout
    assert generate_calls(stub) == []


def test_within_the_limit_generates_once_and_saves_the_mp4(example, stub, tmp_path):
    run(example, stub, tmp_path, "Three morning habits")
    out = tmp_path / "video.mp4"
    done = run(example, stub, tmp_path, "--task-id", TASK_ID, "--max-usd", "2.00", "--out", str(out))
    assert done.returncode == 0, done.stdout + done.stderr
    calls = generate_calls(stub)
    assert len(calls) == 1
    assert calls[0]["body"]["rev"] == 1
    assert out.read_bytes()[4:8] == b"ftyp"


@pytest.mark.parametrize("stub", [("1.50", 0.0)], indirect=True)
def test_low_balance_does_not_generate(example, stub, tmp_path):
    run(example, stub, tmp_path, "Three morning habits")
    done = run(example, stub, tmp_path, "--task-id", TASK_ID, "--max-usd", "5")
    assert done.returncode == 2, done.stdout + done.stderr
    assert "Top up at https://studio.zebracat.ai/developers" in done.stdout
    assert generate_calls(stub) == []


@pytest.mark.parametrize("stub", [("0.00", 20.0)], indirect=True)
def test_unknown_dollar_price_does_not_generate(example, stub, tmp_path):
    run(example, stub, tmp_path, "Three morning habits")
    done = run(example, stub, tmp_path, "--task-id", TASK_ID, "--max-usd", "5")
    assert done.returncode == 2, done.stdout + done.stderr
    assert "price is unknown" in done.stdout
    assert generate_calls(stub) == []


def test_bad_key_fails_with_the_api_message(example, stub, tmp_path):
    done = run(example, stub, tmp_path, "Three morning habits", "--estimate", key="not-a-key")
    assert done.returncode == 1, done.stdout + done.stderr
    assert "Invalid API key" in done.stdout + done.stderr


@pytest.fixture
def cli():
    folder, command, available = EXAMPLES["cli"]
    if not available():
        if os.environ.get("REQUIRE_ALL_EXAMPLES") == "1":
            pytest.fail("cli example cannot run: its tool is not installed")
        pytest.skip("cli example: tool not installed")
    return folder, command


def sign_in(stub, home):
    """What `zebracat login` leaves behind after the browser step."""
    base = f"http://127.0.0.1:{stub[0].server_address[1]}"
    folder = home / ".zebracat"
    folder.mkdir()
    credentials = folder / "credentials.json"
    credentials.touch(mode=0o600)
    credentials.write_text(
        json.dumps(
            {
                "access_token": ACCOUNT_TOKEN,
                "refresh_token": "stub-refresh-token",
                "expires_at": "2099-01-01T00:00:00Z",
                "client_id": "stub-client",
                "token_endpoint": f"{base}/token",
                "base_url": base,
            }
        )
    )


@pytest.mark.parametrize("key", [None, ""])
def test_cli_signed_out_names_both_ways_in(cli, stub, tmp_path, key):
    done = run(cli, stub, tmp_path, "Three morning habits", "--estimate", key=key)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "zebracat login" in done.stderr
    assert "ZEBRACAT_API_KEY" in done.stderr
    assert stub[1].calls == []


def test_cli_account_sign_in_plans_and_prices_in_credits(cli, stub, tmp_path):
    sign_in(stub, tmp_path)
    done = run(cli, stub, tmp_path, "Three morning habits", key=None)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Price: no dollar price (150 credits, plan)" in done.stdout
    assert f"video generate {TASK_ID} --rev 1" in done.stdout
    assert generate_calls(stub) == []


def test_cli_account_sign_in_never_spends_on_max_usd(cli, stub, tmp_path):
    sign_in(stub, tmp_path)
    run(cli, stub, tmp_path, "Three morning habits", key=None)
    done = run(cli, stub, tmp_path, "--task-id", TASK_ID, "--max-usd", "100", key=None)
    assert done.returncode == 2, done.stdout + done.stderr
    assert "--max-usd cannot check" in done.stdout
    assert generate_calls(stub) == []


def test_cli_key_wins_over_an_account_sign_in(cli, stub, tmp_path):
    sign_in(stub, tmp_path)
    done = run(cli, stub, tmp_path, "Three morning habits")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Price: $1.50 (150 credits, plan)" in done.stdout
