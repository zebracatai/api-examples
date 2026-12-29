"""Make a video from an idea or a blog link with the Zebracat Python SDK, and see its price before anything is spent.

    python quickstart.py "Three morning habits that make the day easier"
    python quickstart.py --url https://example.com/blog/post
    python quickstart.py --task-id <task_id> --max-usd 30.00

Without --max-usd it plans the video (free), prints the exact price and stops. With --max-usd it generates only when
the price is known, the balance covers it and it is at or under your limit, then downloads the MP4.

Exit codes: 0 done (or stopped before spending, as asked), 1 API error, 2 not generated (price, balance or limit),
3 the plan has a question for you.
"""

import argparse
import os
import sys
import urllib.request
from decimal import Decimal, InvalidOperation

from zebracat import APIError, InsufficientFundsError, VideoFailedError, Zebracat

BUDGET_STOP = 2
NEEDS_ANSWER = 3


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Plan a Zebracat video, show its price, generate within a limit.")
    parser.add_argument("brief", nargs="?", help="what the video is about, in your own words")
    parser.add_argument("--url", help="a public article or blog URL to turn into a video (instead of a brief)")
    parser.add_argument("--task-id", help="continue a video you already planned")
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--aspect", choices=["vertical", "horizontal", "square"], default="vertical")
    parser.add_argument("--language", default="english", help="spoken language by name (GET /video/languages)")
    parser.add_argument("--estimate", action="store_true", help="price estimate only: creates and spends nothing")
    parser.add_argument("--max-usd", help="generate only when the exact price is at or under this many dollars")
    parser.add_argument("--out", default="video.mp4", help="where to save the finished MP4")
    args = parser.parse_args(argv)
    if not (args.brief or args.url or args.task_id):
        parser.error("give a brief, --url or --task-id")
    return args


def known_usd(quote):
    """The quote's dollar price, or None when it cannot be trusted as a budget (OAuth pool, or 0 for a paid job)."""
    try:
        usd = Decimal(quote["usd"])
    except (TypeError, InvalidOperation):
        return None
    if usd == 0 and quote.get("credits"):
        return None
    return usd


def show_quote(label, quote):
    usd = quote.get("usd")
    price = f"${usd}" if usd is not None else "no dollar price"
    print(f"{label}: {price} ({quote['credits']:g} credits, {quote['basis']}). {quote['why']}")
    enough = "yes" if quote["sufficient"] else "no"
    print(f"Balance: {quote['available']} in the {quote['pool']} pool; enough: {enough}")


def create_request(args):
    request = {"options": {"seconds": args.seconds, "aspect": args.aspect, "language": args.language}}
    if args.url:
        request.update(brief=args.url, input_kind="url")
    else:
        request.update(brief=args.brief)
    return request


def save_video(url, path):
    with urllib.request.urlopen(url) as answer, open(path, "wb") as out:
        out.write(answer.read())
    with open(path, "rb") as saved:
        head = saved.read(12)
    if head[4:8] != b"ftyp":
        raise SystemExit(f"{path} was saved but is not an MP4; open {url} to check it.")
    print(f"Saved {path} ({os.path.getsize(path)} bytes)")


def main(argv=None):
    args = parse_args(argv)
    client = Zebracat()  # reads ZEBRACAT_API_KEY (and ZEBRACAT_BASE_URL, if set)

    if args.estimate:
        answer = client.create_video(**create_request(args), auto_generate=False, dry_run=True)
        show_quote("Estimate", answer["quote"])
        print("Nothing was created or spent.")
        return 0

    task_id = args.task_id
    if not task_id:
        # Planning is free. The SDK sends an Idempotency-Key, so its own retries never start a second plan.
        started = client.create_video(**create_request(args), auto_generate=False)
        task_id = started["task_id"]
        print(f"Planning video {task_id} …")

    video = client.wait_for_video(task_id)
    if video["phase"] == "needs_input":
        question = video["question"]
        print(f"The plan asks: {question['question']}")
        for option in question.get("options") or []:
            print(f"  {option['value']}: {option['label']}")
        print(f"Answer with client.answer_video_question({task_id!r}, question_id={question['id']!r}, answer=...)")
        return NEEDS_ANSWER
    if video["phase"] == "completed":
        save_video(video["video_url"], args.out)
        return 0

    rev = client.get_video_plan(task_id)["rev"]
    quote = client.quote_video(task_id)
    show_quote("Price", quote)
    if video.get("editor_url"):
        print(f"Read or change the plan: {video['editor_url']}")

    if args.max_usd is None:
        print(f"Nothing was spent. To generate: python quickstart.py --task-id {task_id} --max-usd <dollars>")
        return 0
    usd = known_usd(quote)
    if usd is None:
        print("Not generated: the dollar price is unknown, so it cannot be checked against --max-usd.")
        return BUDGET_STOP
    if not quote["sufficient"]:
        print("Not generated: your API balance does not cover it. Top up at https://studio.zebracat.ai/developers")
        return BUDGET_STOP
    if usd > Decimal(args.max_usd):
        print(f"Not generated: ${usd} is over your limit of ${args.max_usd}.")
        return BUDGET_STOP

    # Generate spends. rev makes it film exactly the plan priced above (409 if it changed since); the key makes a
    # retry of this line safe.
    client.generate_video(task_id, rev=rev, idempotency_key=f"generate-{task_id}-{rev}")
    print(f"Generating for ${usd} …")
    video = client.wait_for_video(task_id)
    save_video(video["video_url"], args.out)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except InsufficientFundsError as err:
        print(f"Not generated: {err} Top up: {err.topup_url}", file=sys.stderr)
        sys.exit(BUDGET_STOP)
    except VideoFailedError as err:
        print(f"The video stopped: {err}", file=sys.stderr)
        sys.exit(1)
    except APIError as err:
        print(f"Zebracat API error: {err}", file=sys.stderr)
        sys.exit(1)
