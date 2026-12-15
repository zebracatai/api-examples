# Get told when a video is ready: webhooks

Instead of polling `GET /videos/{task_id}`, give Zebracat an HTTPS address and it posts each event there:
`video.completed` with the `video_url`, `video.failed` with the reason, and the other events in the
[webhooks guide](https://api.zebracat.ai/docs/guides/webhooks.md). These receivers check every request's signature
before they trust it.

| Folder | Run it |
|---|---|
| [python](python) | `python receiver.py --port 8000` (standard library only) |
| [javascript](javascript) | `node receiver.mjs --port 8000` (Node 18+, no dependencies) |

## 1. Register your address

The address must be public `https`; Zebracat does not follow redirects. For an account-wide webhook:

```sh
curl -sS -X POST https://api.zebracat.ai/api/v1/public/webhooks \
  -H "X-API-KEY: $ZEBRACAT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/hooks/zebracat", "events": ["video.completed", "video.failed"]}'
```

The answer carries `secret` (`whsec-…`). Registering is free. For one video only, send `webhook_url` with
`POST /videos` instead; that answer carries a `webhook_secret` for that video alone.

## 2. Run a receiver

```sh
export ZEBRACAT_WEBHOOK_SECRET=whsec-...
python python/receiver.py --port 8000
```

Put it behind your HTTPS address (a reverse proxy, or a tunnel while you try it). It prints one JSON line per event.

## 3. Send a test event

```sh
curl -sS -X POST https://api.zebracat.ai/api/v1/public/webhooks/<webhook_id>/test -H "X-API-KEY: $ZEBRACAT_API_KEY"
```

Zebracat sends one signed `webhook.test` event and answers whether your receiver took it (`"delivered": true`). It
costs nothing.

## What the receivers check

- `X-Webhook-Signature-Timestamped` is the HMAC-SHA256, keyed with your secret, of
  `"{X-Webhook-Id}.{X-Webhook-Timestamp}.{raw body}"`, compared in constant time.
- The timestamp is at most five minutes old, so a captured request cannot be replayed later.
- An `X-Webhook-Id` already handled is answered `200` and skipped: Zebracat retries after a `5xx`, a `429` or a
  timeout, and events can arrive twice or out of order.

Anything else gets `401`. Answer within 10 seconds and do slow work, such as downloading the video, afterwards. The
receivers keep handled ids in memory; use your database in production. Treat `GET /videos/{task_id}` as the truth.
