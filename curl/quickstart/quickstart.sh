#!/usr/bin/env bash
# Make a video from an idea or a blog link with plain HTTP (curl + jq), and see its price before anything is spent.
#
#   ./quickstart.sh "Three morning habits that make the day easier"
#   ./quickstart.sh --url https://example.com/blog/post
#   ./quickstart.sh --task-id <task_id> --max-usd 30.00
#
# Without --max-usd it plans the video (free), prints the exact price and stops. With --max-usd it generates only
# when the price is known, the balance covers it and it is at or under your limit, then downloads the MP4.
#
# Exit codes: 0 done (or stopped before spending, as asked), 1 API error, 2 not generated (price, balance or
# limit), 3 the plan has a question for you.
set -euo pipefail

API="${ZEBRACAT_BASE_URL:-https://api.zebracat.ai}/api/v1/public"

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
    -h|--help) sed -n '2,12p' "$0" | cut -c3-; exit 0 ;;
    -*) echo "Unknown option $1" >&2; exit 1 ;;
    *) brief="$1"; shift ;;
  esac
done
if [ -z "$brief$url$task_id" ]; then
  echo "Give a brief, --url or --task-id." >&2
  exit 1
fi
: "${ZEBRACAT_API_KEY:?Set ZEBRACAT_API_KEY (create a key at https://studio.zebracat.ai/developers)}"

# One call: prints the body on success, the API's error envelope on stderr (and exits 1) otherwise.
api() {
  local method="$1" path="$2" body="${3:-}" extra=()
  [ -n "${IDEMPOTENCY_KEY:-}" ] && extra+=(-H "Idempotency-Key: $IDEMPOTENCY_KEY")
  [ -n "$body" ] && extra+=(-H "Content-Type: application/json" --data "$body")
  local answer status
  answer=$(curl -sS -X "$method" "$API$path" -H "X-API-KEY: $ZEBRACAT_API_KEY" "${extra[@]}" -w $'\n%{http_code}')
  status="${answer##*$'\n'}"
  answer="${answer%$'\n'*}"
  if [ "$status" -ge 400 ]; then
    echo "Zebracat API error $status: $(jq -r '[.code, .error, .hint, "request " + (.request_id // "-")] | map(select(.)) | join(" | ")' <<<"$answer")" >&2
    [ "$status" -eq 402 ] && exit 2
    exit 1
  fi
  printf '%s' "$answer"
}

show_quote() {
  jq -r --arg label "$1" '"\($label): " + (if .usd == null then "no dollar price" else "$" + .usd end)
    + " (\(.credits) credits, \(.basis)). \(.why)\nBalance: \(.available) in the \(.pool) pool; enough: \(if .sufficient then "yes" else "no" end)"'
}

request=$(jq -nc --arg brief "$brief" --arg url "$url" --argjson seconds "$seconds" --arg aspect "$aspect" \
  --arg language "$language" '
  {options: {seconds: $seconds, aspect: $aspect, language: $language}, auto_generate: false}
  + (if $url != "" then {brief: $url, input_kind: "url"} else {brief: $brief} end)')

if [ "$estimate" -eq 1 ]; then
  api POST /videos "$(jq -c '. + {dry_run: true}' <<<"$request")" | jq '.quote' | show_quote Estimate
  echo "Nothing was created or spent."
  exit 0
fi

if [ -z "$task_id" ]; then
  # Planning is free. Resending a request with the same Idempotency-Key answers the same plan, not a second one.
  task_id=$(IDEMPOTENCY_KEY="plan-$(date +%s)-$RANDOM" api POST /videos "$request" | jq -r .task_id)
  echo "Planning video $task_id …"
fi

# Wait until the video stops changing on its own: poll_after_s is null at plan_ready, needs_input and the end.
wait_for_video() {
  local video wait
  while true; do
    video=$(api GET "/videos/$task_id")
    case "$(jq -r .phase <<<"$video")" in
      failed|cancelled) echo "The video stopped: $(jq -c .error <<<"$video")" >&2; exit 1 ;;
    esac
    wait=$(jq -r '.poll_after_s // empty' <<<"$video")
    if [ -z "$wait" ]; then
      printf '%s' "$video"
      return
    fi
    sleep "$wait"
  done
}

save_video() {
  curl -sS -L -o "$out" "$1"
  if [ "$(head -c 8 "$out" | tail -c 4)" != "ftyp" ]; then
    echo "$out was saved but is not an MP4; open $1 to check it." >&2
    exit 1
  fi
  echo "Saved $out ($(wc -c <"$out" | tr -d ' ') bytes)"
}

video=$(wait_for_video)
case "$(jq -r .phase <<<"$video")" in
  needs_input)
    jq -r '"The plan asks: \(.question.question)", (.question.options // [] | .[] | "  \(.value): \(.label)")' <<<"$video"
    echo "Answer: POST $API/videos/$task_id/answer {\"question_id\": \"$(jq -r .question.id <<<"$video")\", \"answer\": \"…\"}"
    exit 3 ;;
  completed)
    save_video "$(jq -r .video_url <<<"$video")"
    exit 0 ;;
esac

rev=$(api GET "/videos/$task_id/plan" | jq -r .rev)
quote=$(api GET "/videos/$task_id/quote")
show_quote Price <<<"$quote"
editor=$(jq -r '.editor_url // empty' <<<"$video")
[ -n "$editor" ] && echo "Read or change the plan: $editor"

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

# Generate spends. rev makes it film exactly the plan priced above (409 if it changed since); the key makes a retry
# of this line safe.
IDEMPOTENCY_KEY="generate-$task_id-$rev" api POST "/videos/$task_id/generate" "{\"rev\": $rev}" >/dev/null
echo "Generating for \$$(jq -r .usd <<<"$quote") …"
video=$(wait_for_video)
save_video "$(jq -r .video_url <<<"$video")"
