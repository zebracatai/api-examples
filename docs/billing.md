# What a call costs

| Call | Costs |
|---|---|
| Plan a video: `POST /videos` with `auto_generate: false` | free |
| Read it, change the plan, read its quote: `GET /videos/{task_id}/quote` | free |
| Any call with `dry_run: true` | free: it answers the quote and makes nothing |
| Generate: `POST /videos/{task_id}/generate` | the quote's `usd` from your API dollar balance, or its `credits` from your plan with an account sign-in |
| `POST /videos` with `auto_generate` left at `true` | plans and generates in one call, so it spends |

One balance pays for every video, image, voice and music model; [models](../models) has one example for each.

The quickstarts always plan with `auto_generate: false` and generate only when you pass `--max-usd`.

## The quote

`GET /videos/{task_id}/quote` answers `{pool, credits, usd, basis, available, sufficient, why}`:

- `usd`: the price in dollars on an API key; `null` with an account sign-in, which pays `credits` from your plan. The examples treat `null`, or `0` while `credits` is above `0`, as an
  unknown price and do not generate.
- `sufficient: false`: your balance does not cover it; Generate would answer `402` with a `topup_url`.
- `basis`: `plan` for the exact price of this plan, `estimate` for a `dry_run` before planning.

A paid job holds its price when it starts, charges it when the video is made, and releases it in full if the job
fails. Generate with the same `Idempotency-Key` twice and you pay once.

Full guide: https://api.zebracat.ai/docs/guides/costs.md
