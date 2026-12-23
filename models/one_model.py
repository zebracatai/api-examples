"""What every example in this folder shares: ask the price, stop, and make the file only within --max-usd.

Exit codes: 0 done (or stopped before spending, as asked), 1 API error, 2 not made (price, balance, limit or plan).
"""

import argparse
import hashlib
import json
import os
import sys
import urllib.request
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import PurePosixPath
from urllib.parse import urlsplit

from zebracat import APIError, InsufficientFundsError, Zebracat

NOT_MADE = 2


def known_usd(quote):
    """The quote's dollar price, or None when it cannot be trusted as a budget (no dollars, or 0 for a paid job)."""
    try:
        usd = Decimal(quote["usd"])
    except (TypeError, InvalidOperation):
        return None
    if usd == 0 and quote.get("credits"):
        return None
    return usd


def dollars(text):
    try:
        limit = Decimal(text)
    except InvalidOperation:
        limit = Decimal("NaN")
    if not limit.is_finite():
        raise argparse.ArgumentTypeError(f"{text!r} is not an amount in dollars, like 5 or 2.50")
    return limit


def save(result, name):
    """Download the finished file; a voice design has several candidates instead of one file."""
    urls = [result["url"]] if result.get("url") else [c["audio_url"] for c in result["candidates"]]
    for number, url in enumerate(urls, start=1):
        path = name + (f"-{number}" if len(urls) > 1 else "") + PurePosixPath(urlsplit(url).path).suffix
        with urllib.request.urlopen(url) as answer, open(path, "wb") as out:
            out.write(answer.read())
        print(f"Saved {path} ({os.path.getsize(path)} bytes)")


def make(operation, model, request, args):
    client = Zebracat()  # reads ZEBRACAT_API_KEY (and ZEBRACAT_BASE_URL, if set)
    call = getattr(client, operation)

    # dry_run checks the request and answers its price. It makes nothing and spends nothing.
    quote = call(**request, dry_run=True)["quote"]
    usd = known_usd(quote)
    print(f"{model}: {'no dollar price' if usd is None else f'${usd}'}. {quote['why']}")
    if args.max_usd is None:
        print(f"Nothing was spent. To make it: python {os.path.basename(sys.argv[0])} --max-usd <dollars>")
        return 0
    if usd is None:
        print("Not made: the dollar price is unknown, so it cannot be checked against --max-usd.")
        return NOT_MADE
    if usd > args.max_usd:
        print(f"Not made: ${usd} is over your limit of ${args.max_usd}.")
        return NOT_MADE
    if not quote["sufficient"]:
        print("Not made: your API balance does not cover it. Top up at https://studio.zebracat.ai/developers")
        return NOT_MADE

    # The same request sends the same key, so a second run within 24 hours answers the first file and pays once.
    key = hashlib.sha256(json.dumps([operation, request], sort_keys=True).encode()).hexdigest()
    if args.again:
        key = uuid.uuid4().hex
    job = call(**request, idempotency_key=key)
    print(f"Making it for ${usd} (media {job['media_id']}) …")
    while job["status"] not in ("done", "failed"):
        job = client.get_media(job["media_id"], wait_s=30)
    if job["status"] == "failed":
        print(f"It failed and was not charged: {job['error']['message']} Try again with --again.", file=sys.stderr)
        return 1
    save(job["result"], os.path.join(args.out_dir, model.lower().replace(" ", "-")))
    return 0


def run(operation, model, request):
    """Run one example: `operation` is the SDK method, `request` its body."""
    parser = argparse.ArgumentParser(description=f"Show what one {model} request costs, and make it within a limit.")
    parser.add_argument("--max-usd", type=dollars, help="make the file when its price is at or under this many dollars")
    parser.add_argument("--again", action="store_true", help="with --max-usd: make a new file and pay again")
    parser.add_argument("--out-dir", default=".", help="where to save the file")
    try:
        sys.exit(make(operation, model, request, parser.parse_args()))
    except InsufficientFundsError as err:
        print(f"Not made: {err} {err.topup_url or err.upgrade_url or ''}".rstrip(), file=sys.stderr)
        sys.exit(NOT_MADE)
    except APIError as err:
        print(f"Zebracat API error: {err}", file=sys.stderr)
        sys.exit(1)
