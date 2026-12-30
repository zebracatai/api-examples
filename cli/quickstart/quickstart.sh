#!/usr/bin/env bash
# Make a video from an idea or a blog link with the Zebracat CLI, and see its price before anything is spent.
#
#   ./quickstart.sh "Three morning habits that make the day easier"
#   ./quickstart.sh --url https://example.com/blog/post
#   ./quickstart.sh --task-id <task_id> --max-usd 30.00
#
# Without --max-usd it plans the video (free), prints the exact price and stops. With --max-usd it generates only
# when the price is known, the balance covers it and it is at or under your limit, then downloads the MP4.
#
# Needs: zebracat (https://github.com/zebracatai/zebracat-cli) and jq.
# Sign in: `zebracat login` (your Zebracat account, plan credits) or ZEBRACAT_API_KEY (API dollars, and --max-usd).
# Exit codes: 0 done (or stopped before spending, as asked), 1 API error, 2 not generated (price, balance or
# limit), 3 the plan has a question for you.
set -euo pipefail

ZEBRACAT="${ZEBRACAT_BIN:-zebracat}"
# The CLI has its own exit codes (3 is a sign-in error there), so any CLI failure is reported as an API error.
zc() { "$ZEBRACAT" "$@" || exit 1; }

brief="" url="" task_id="" max_usd="" estimate=0 out="video.mp4"
seconds=30 aspect=vertical language=english
while [ $# -gt 0 ]; do
  case "$1" in
    --url) url="$2"; shift 2 ;;
    --task-id) task_id="$2"; shift 2 ;;
    --max-usd) max_usd="$2"; shift 2 ;;
    --seconds) seconds="$2"; shift 2 ;;
    --aspect) aspect="$2"; shift 2 ;;
    --language) language="$2"; shift 2 ;;
    --out) out="$2"; shift 2 ;;
    --estimate) estimate=1; shift ;;
    -h|--help) sed -n '2,14p' "$0" | cut -c3-; exit 0 ;;
    -*) echo "Unknown option $1" >&2; exit 1 ;;
    *) brief="$1"; shift ;;
  esac
done
if [ -z "$brief$url$task_id" ]; then
  echo "Give a brief, --url or --task-id." >&2
  exit 1
fi
# `auth status` makes no request and exits 0 signed out too, so its answer is what counts.
if [ -z "${ZEBRACAT_API_KEY:-}" ] && [ "$(zc auth status --json | jq -r .authenticated)" != "true" ]; then
  echo "Not signed in. Run: zebracat login (your Zebracat account, spends plan credits)," >&2
  echo "or set ZEBRACAT_API_KEY (spends API dollars; create a key at https://studio.zebracat.ai/developers)." >&2
  exit 1
fi

show_quote() {
  jq -r --arg label "$1" '"\($label): " + (if .usd == null then "no dollar price" else "$" + .usd end)
    + " (\(.credits) credits, \(.basis)). \(.why)\nBalance: \(.available) in the \(.pool) pool; enough: \(if .sufficient then "yes" else "no" end)"'
}

create=(video create --json --seconds "$seconds" --aspect "$aspect" --language "$language")
if [ -n "$url" ]; then create+=(--url "$url"); else create+=(--brief "$brief"); fi

if [ "$estimate" -eq 1 ]; then
  zc "${create[@]}" --dry-run </dev/null | jq .quote | show_quote Estimate
  echo "Nothing was created or spent."
  exit 0
fi

if [ -z "$task_id" ]; then
  # Planning is free. --plan-only --wait returns at plan_ready (or needs_input) with the plan and its quote.
  video=$(zc "${create[@]}" --plan-only --wait </dev/null)
  task_id=$(jq -r .task_id <<<"$video")
  echo "Planned video $task_id"
else
  video=$(zc video status "$task_id" --json --wait)
fi

case "$(jq -r .phase <<<"$video")" in
  needs_input)
    jq -r '"The plan asks: \(.question.question)", (.question.options // [] | .[] | "  \(.value): \(.label)")' <<<"$video"
    echo "Answer: $ZEBRACAT video answer $task_id --question $(jq -r .question.id <<<"$video") --answer \"…\""
    exit 3 ;;
  completed)
    zc video download "$task_id" -o "$out" >/dev/null
    echo "Saved $out"
    exit 0 ;;
esac

rev=$(zc plan show "$task_id" --json | jq -r .rev)
quote=$(zc video quote "$task_id" --json)
show_quote Price <<<"$quote"
editor=$(jq -r '.editor_url // empty' <<<"$video")
[ -n "$editor" ] && echo "Read or change the plan: $editor"

# Plan credits have no dollar price, so --max-usd cannot guard them: the CLI's own price question does.
if [ "$(jq -r .pool <<<"$quote")" = "account" ]; then
  echo "Nothing was spent. Your account pays in plan credits, which --max-usd cannot check."
  echo "To generate (it shows the price and asks first): $ZEBRACAT video generate $task_id --rev $rev --human"
  [ -z "$max_usd" ] || exit 2
  exit 0
fi
if [ -z "$max_usd" ]; then
  echo "Nothing was spent. To generate: ./quickstart.sh --task-id $task_id --max-usd <dollars>"
  exit 0
fi
# Dollars to cents, so the limit check is integer maths. An empty, null or 0-for-a-paid-job price is unknown.
cents=$(jq -r 'if .usd == null then "" else ((.usd | tonumber) * 100 | round) as $c
  | if $c == 0 and .credits > 0 then "" else $c end end' <<<"$quote")
limit=$(jq -rn --arg m "$max_usd" '$m | tonumber * 100 | round')
if [ -z "$cents" ]; then
  echo "Not generated: the dollar price is unknown, so it cannot be checked against --max-usd."
  exit 2
fi
if [ "$(jq -r .sufficient <<<"$quote")" != "true" ]; then
  echo "Not generated: your API balance does not cover it. Top up at https://studio.zebracat.ai/developers"
  exit 2
fi
if [ "$cents" -gt "$limit" ]; then
  echo "Not generated: \$$(jq -r .usd <<<"$quote") is over your limit of \$$max_usd."
  exit 2
fi

# Generate spends. --rev films exactly the plan priced above; the key makes a retry of this line safe.
echo "Generating for \$$(jq -r .usd <<<"$quote") …"
zc video generate "$task_id" --rev "$rev" --yes --wait --json \
  --idempotency-key "generate-$task_id-$rev" >/dev/null
zc video download "$task_id" -o "$out" >/dev/null
if [ "$(head -c 8 "$out" | tail -c 4)" != "ftyp" ]; then
  echo "$out was saved but is not an MP4." >&2
  exit 1
fi
echo "Saved $out ($(wc -c <"$out" | tr -d ' ') bytes)"
