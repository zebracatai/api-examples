# Errors

Every error has the same JSON body. Branch on `code`; show `error` to a person; quote `request_id` to support.

```json
{
  "error": "Your API balance does not cover this call.",
  "code": "insufficient_balance",
  "type": "insufficient_funds",
  "retryable": false,
  "pool": "api_dollar",
  "required_usd": "30.00",
  "available_usd": "0.00",
  "topup_url": "https://studio.zebracat.ai/developers",
  "hint": "Top up your API balance on the Developers page.",
  "docs_url": "https://api.zebracat.ai/docs/guides/errors#insufficient_balance",
  "request_id": "5b9e1c0a3f2d4e8b"
}
```

| HTTP | `type` | What to do |
|---|---|---|
| 400, 422 | `invalid_request` | fix the request; `field`, `allowed_values` and `hint` say how |
| 401 | `authentication` | send a valid `X-API-KEY` |
| 402 | `insufficient_funds` | open `topup_url`, or lower the cost; the quote shows the amount |
| 403 | `permission` | the key cannot do this |
| 404 | `not_found` | a wrong id, or a task on another account |
| 409 | `conflict` | the state changed (a stale plan revision, already generating): read again, then decide |
| 429 | `rate_limited` | wait `Retry-After` seconds |
| 503 | `unavailable` | retry with backoff |

The examples exit with the same codes in every language: `0` done or stopped before spending, `1` an API error, `2`
not generated (price unknown, balance too low or over your limit), `3` the plan asks you a question.

Every code: https://api.zebracat.ai/docs/guides/errors.md. Limits: https://api.zebracat.ai/docs/guides/rate-limits.md
