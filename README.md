# Zebracat API examples

Small programs that make an AI video with the Zebracat API, in Python, JavaScript, plain HTTP (cURL) and the
command line, plus three n8n workflows. Each one plans the video, shows its exact price and generates only when you
say how much one video may cost.

| Folder | Uses | Run it |
|---|---|---|
| [python/quickstart](python/quickstart) | the Python SDK, [`zebracat`](https://pypi.org/project/zebracat/) | `python quickstart.py "your idea"` |
| [javascript/quickstart](javascript/quickstart) | the Node SDK, [`@zebracat/sdk`](https://www.npmjs.com/package/@zebracat/sdk) | `node quickstart.mjs "your idea"` |
| [curl/quickstart](curl/quickstart) | plain HTTP with curl and jq | `./quickstart.sh "your idea"` |
| [cli/quickstart](cli/quickstart) | the [Zebracat CLI](https://github.com/zebracatai/zebracat-cli) | `./quickstart.sh "your idea"` |
| [n8n/google-sheets-to-drive](n8n/google-sheets-to-drive) | n8n, Google Sheets, Google Drive | import `workflow.json` |
| [n8n/rss-to-video](n8n/rss-to-video) | n8n, an RSS feed, Slack (optional) | import `workflow.json` |
| [n8n/prompt-to-youtube-short](n8n/prompt-to-youtube-short) | n8n Forms; YouTube through Zebracat (optional) | import `workflow.json` |

The n8n workflows ship inactive, with `maxUsd` at 0 (plan and price only) and publishing off.

## Before you start

1. Create an API key at https://studio.zebracat.ai/developers. API keys pay from the API dollar balance.
2. Put it in your environment. The examples never take a key as an argument and never print it.

   ```sh
   export ZEBRACAT_API_KEY=sk-...
   ```

## How every example works

1. `--estimate` asks for a price estimate (`dry_run`). It creates nothing and spends nothing.
2. Without `--max-usd`, the example plans the video (`POST /api/v1/public/videos` with `auto_generate: false`),
   waits for the plan, prints its exact price (`GET /videos/{task_id}/quote`) and stops. Planning is free.
3. With `--task-id <id> --max-usd <dollars>`, it generates that plan only when the dollar price is known, your
   balance covers it, and it is at or under your limit. Then it waits and saves the MP4.

```sh
python quickstart.py "Three morning habits that make the day easier"
# Planning video 6f1c2d3e… …
# Price: $1.50 (150 credits, plan). 30 seconds of AI video at the balanced quality.
# Balance: 20.0 in the api_dollar pool; enough: yes
# Read or change the plan: https://studio.zebracat.ai/storyboard/…
# Nothing was spent. To generate: python quickstart.py --task-id 6f1c2d3e… --max-usd <dollars>

python quickstart.py --task-id 6f1c2d3e… --max-usd 2.00
```

The output above comes from the test stand-in and shows the shape only. Your price comes from your own plan.

Generate sends an Idempotency-Key made from the task and the plan revision, so running the same command twice
does not pay twice. Exit codes are the same in every example: `0` done or stopped before spending, `1` API error,
`2` not generated (price unknown, balance too low or over your limit), `3` the plan asks you a question.

More on prices and the video lifecycle: https://api.zebracat.ai/docs

## Legacy routes

`/v1/video/idea`, `/v1/video/blog`, `/v1/video/script`, `/v1/video/status` and the other `/video/*` creators from
older guides still answer, and they are legacy. New code should use `POST /videos` as these examples do. The
[migration guide](https://api.zebracat.ai/docs/guides/migrating-to-v2.md) maps each old call to the new one.

## Checks

CI runs on every push and pull request: ruff, a syntax check of every example, shellcheck, the n8n workflow
checks, and the tests. The tests run each example against a local stand-in for the API
([tests/stub_api.py](tests/stub_api.py)), so CI never calls Zebracat and never spends anything.

```sh
pip install -r python/quickstart/requirements.txt pytest ruff
(cd javascript/quickstart && npm ci)
npm install -g @zebracat/cli
pytest
python scripts/validate_workflows.py
```

`tests/n8n_e2e.py` runs the RSS and Shorts workflows inside a throwaway n8n 3.5.8 in Docker against the same
stand-in. It is not part of CI:

```sh
python tests/n8n_e2e.py rss-to-video
python tests/n8n_e2e.py prompt-to-youtube-short
```

## Help

Questions about the API or these examples: support@zebracat.ai.

MIT licensed.
