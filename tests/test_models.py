"""Runs every example in models/ against the stub API: the price alone spends nothing, and only --max-usd makes a file.
Nothing here reaches the real API."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from stub_api import CLIP_SECONDS, MEDIA_ROUTES, serve

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
sys.path.insert(0, str(MODELS))

import check_models  # noqa: E402

EXAMPLES = check_models.examples()
FILES = sorted(name for name, _ in EXAMPLES.values())


@pytest.fixture
def stub(request):
    usd, balance = getattr(request, "param", ("1.50", 20.0))
    server, state = serve(usd=usd, balance=balance)
    yield server, state
    server.shutdown()


def run(file, stub, *args, key="sk-test"):
    env = {**os.environ, "ZEBRACAT_BASE_URL": f"http://127.0.0.1:{stub[0].server_address[1]}"}
    env.pop("ZEBRACAT_API_KEY", None)
    if key:
        env["ZEBRACAT_API_KEY"] = key
    return subprocess.run(
        [sys.executable, file, *args], cwd=MODELS, env=env, capture_output=True, text=True, timeout=60
    )


def paid_calls(stub):
    return [c for c in stub[1].calls if c["path"] in MEDIA_ROUTES and not c["body"].get("dry_run")]


@pytest.mark.parametrize("file", FILES)
def test_price_first_then_make_within_the_limit(file, stub, tmp_path):
    shown = run(file, stub)
    assert shown.returncode == 0, shown.stderr
    assert "$1.50" in shown.stdout and "Nothing was spent." in shown.stdout
    assert paid_calls(stub) == []

    made = run(file, stub, "--max-usd", "2", "--out-dir", str(tmp_path))
    assert made.returncode == 0, made.stdout + made.stderr
    assert len(paid_calls(stub)) == 1
    assert len(list(tmp_path.iterdir())) == (3 if file == "voice-design-1.py" else 1)


@pytest.mark.parametrize(
    ("stub", "limit", "reason"),
    [
        (("1.50", 20.0), "1", "over your limit"),
        (("1.50", 0.0), "2", "does not cover it"),
        (("0.00", 20.0), "2", "price is unknown"),
        ((None, 20.0), "2", "price is unknown"),
    ],
    indirect=["stub"],
)
def test_not_made(stub, limit, reason):
    done = run("kling-video-3-pro.py", stub, "--max-usd", limit)
    assert done.returncode == 2, done.stdout + done.stderr
    assert reason in done.stdout
    assert paid_calls(stub) == []


def test_a_failed_job_says_why_and_saves_nothing(stub, tmp_path):
    stub[1].media_ends = "failed"
    done = run("flux-2-klein.py", stub, "--max-usd", "2", "--out-dir", str(tmp_path))
    assert done.returncode == 1
    assert "not charged: The model refused the prompt." in done.stderr
    assert list(tmp_path.iterdir()) == []


def test_a_limit_that_is_not_an_amount_is_refused(stub):
    assert "not an amount" in run("kling-video-3-pro.py", stub, "--max-usd", "nan").stderr
    assert stub[1].calls == []


def test_the_same_request_twice_is_one_job_unless_again(stub, tmp_path):
    args = ("--max-usd", "2", "--out-dir", str(tmp_path))
    run("flux-2-klein.py", stub, *args)
    run("flux-2-klein.py", stub, *args)
    assert len(stub[1].media) == 1
    run("flux-2-klein.py", stub, *args, "--again")
    assert len(stub[1].media) == 2


def test_check_finds_none_missing_and_none_extra(stub):
    done = run("check_models.py", stub)
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stdout.count("0 missing, 0 extra") == 2
    assert "not on your plan: nano-banana-2-lite" in done.stdout
    assert run("check_models.py", stub, key=None).stdout.count("0 missing, 0 extra") == 1


def test_check_fails_on_a_missing_an_extra_and_an_empty_list():
    assert not check_models.compare("list", ["a", "b"], ["a"])
    assert not check_models.compare("list", ["a"], ["a", "b"])
    assert not check_models.compare("list", [], [])


def test_clip_lengths_are_in_each_models_range():
    for model, (low, high) in CLIP_SECONDS.items():
        assert low <= EXAMPLES[model][1].REQUEST["seconds"] <= high, model


def test_readme_links_every_example():
    readme = (ROOT / "README.md").read_text()
    assert [file for file in FILES if f"(models/{file})" not in readme] == []
