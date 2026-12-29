# cURL quickstart

The same flow with plain HTTP, so you can see every request. Needs bash, curl and jq.

```sh
export ZEBRACAT_API_KEY=sk-...

./quickstart.sh --estimate "Three morning habits that make the day easier"   # price estimate, creates nothing
./quickstart.sh "Three morning habits that make the day easier"              # plan (free) and price
./quickstart.sh --url https://example.com/blog/post                          # same, from an article
./quickstart.sh --task-id <task_id> --max-usd 30.00                          # generate within $30.00, save video.mp4
```

The calls it makes, in order:

| Step | Request |
|---|---|
| estimate | `POST /api/v1/public/videos` with `"dry_run": true` |
| plan | `POST /api/v1/public/videos` with `"auto_generate": false` and an `Idempotency-Key` |
| wait | `GET /api/v1/public/videos/{task_id}`, again after `poll_after_s` seconds |
| price | `GET /api/v1/public/videos/{task_id}/plan` for `rev`, then `GET /api/v1/public/videos/{task_id}/quote` |
| generate | `POST /api/v1/public/videos/{task_id}/generate` with `{"rev": N}` and `Idempotency-Key: generate-{task_id}-{rev}` |
| save | download `video_url` from the finished task |

Every request sends `X-API-KEY: $ZEBRACAT_API_KEY`.
