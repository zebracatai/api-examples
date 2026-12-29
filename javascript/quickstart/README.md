# JavaScript quickstart

Plans a video, prints its exact price and generates only within your limit. Uses the
[Node SDK](https://github.com/zebracatai/zebracat-node). Needs Node.js 20 or newer.

```sh
npm ci
export ZEBRACAT_API_KEY=sk-...

node quickstart.mjs --estimate "Three morning habits that make the day easier"   # price estimate, creates nothing
node quickstart.mjs "Three morning habits that make the day easier"              # plan (free) and price
node quickstart.mjs --url https://example.com/blog/post                          # same, from an article
node quickstart.mjs --task-id <task_id> --max-usd 30.00                          # generate within $30.00, save video.mp4
```

Options: `--seconds 30`, `--aspect vertical|horizontal|square`, `--language english`, `--out video.mp4`.
`node quickstart.mjs --help` lists them all.
