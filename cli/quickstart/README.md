# CLI quickstart

The same flow with the [Zebracat CLI](https://github.com/zebracatai/zebracat-cli). Needs the CLI and jq.

```sh
npm install -g @zebracat/cli      # or: brew install zebracatai/tap/zebracat
export ZEBRACAT_API_KEY=sk-...

./quickstart.sh --estimate "Three morning habits that make the day easier"   # price estimate, creates nothing
./quickstart.sh "Three morning habits that make the day easier"              # plan (free) and price
./quickstart.sh --task-id <task_id> --max-usd 30.00                          # generate within $30.00, save video.mp4
```

The commands it runs: `zebracat video create --plan-only --wait --json`, `zebracat plan show`,
`zebracat video quote`, then `zebracat video generate --rev N --yes --wait --idempotency-key …` and
`zebracat video download`.
