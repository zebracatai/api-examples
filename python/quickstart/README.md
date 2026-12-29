# Python quickstart

Plans a video, prints its exact price and generates only within your limit. Uses the
[Python SDK](https://github.com/zebracatai/zebracat-python). Needs Python 3.9 or newer.

```sh
pip install -r requirements.txt
export ZEBRACAT_API_KEY=sk-...

python quickstart.py --estimate "Three morning habits that make the day easier"   # price estimate, creates nothing
python quickstart.py "Three morning habits that make the day easier"              # plan (free) and price
python quickstart.py --url https://example.com/blog/post                          # same, from an article
python quickstart.py --task-id <task_id> --max-usd 30.00                          # generate within $30.00, save video.mp4
```

Options: `--seconds 30`, `--aspect vertical|horizontal|square`, `--language english`, `--out video.mp4`.
`python quickstart.py --help` lists them all.
