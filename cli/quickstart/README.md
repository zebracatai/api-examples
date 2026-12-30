# CLI quickstart

The same flow with the [Zebracat CLI](https://github.com/zebracatai/zebracat-cli). Needs the CLI and jq.

```sh
npm install -g @zebracat/cli      # or: brew install zebracatai/tap/zebracat
zebracat login                    # or: export ZEBRACAT_API_KEY=sk-...

./quickstart.sh --estimate "Three morning habits that make the day easier"   # price estimate, creates nothing
./quickstart.sh "Three morning habits that make the day easier"              # plan (free) and price
./quickstart.sh --task-id <task_id> --max-usd 30.00                          # generate within $30.00, save video.mp4
```

## Sign in

| Way | How | Pays from |
|---|---|---|
| Your Zebracat account | `zebracat login` opens your browser (over SSH it prints a link and asks for a code) | your plan's credits |
| API key | `export ZEBRACAT_API_KEY=sk-...`, from https://studio.zebracat.ai/developers | your API dollar balance |

A set `ZEBRACAT_API_KEY` wins over the account. `--max-usd` is a limit in dollars, so it needs an API key: with your
account the example prints the price in credits and the `zebracat video generate` command, which asks before it spends.

The commands it runs: `zebracat video create --plan-only --wait --json`, `zebracat plan show`,
`zebracat video quote`, then `zebracat video generate --rev N --yes --wait --idempotency-key …` and
`zebracat video download`.
