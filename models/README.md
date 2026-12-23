# One example per model

One short program for each video, image, voice, music and sound effect model of the API. One API dollar balance pays
for all of them. The [table in the main README](../README.md#one-example-per-model) says what each model is good for.
Needs Python 3.9 or newer.

```sh
pip install -r ../python/quickstart/requirements.txt
export ZEBRACAT_API_KEY=sk-...

python kling-video-3-pro.py                 # its price; spends nothing
python kling-video-3-pro.py --max-usd 5     # makes it when the price is $5 or less, saves the file here
```

Change the prompt, length or shape in the `REQUEST` at the top of the file. Options: `--out-dir <folder>`, and
`--again` to make a new file from the same request and pay again. Without `--again`, running the same request twice
within 24 hours answers the first file and pays once.

## The price, before you pay

- **From the example:** it sends the request with `dry_run: true`. The API checks it and answers `usd`, and makes
  nothing. The same call by hand:

  ```sh
  curl -sS -X POST https://api.zebracat.ai/api/v1/public/clips/generate \
    -H "X-API-KEY: $ZEBRACAT_API_KEY" -H "Content-Type: application/json" \
    -d '{"model": "kling-video-3-pro", "prompt": "A lighthouse in a storm", "seconds": 5, "dry_run": true}' | jq .usd
  ```

- **Without a key:** the [price list](https://api.zebracat.ai/docs/guides/models.md) has every model.

No price is written in this repository, because prices can change. Clips, music and sound effects need some balance
even for a `dry_run`; an empty one answers `402 insufficient_credits`.

## What your plan changes

The balance pays for every model, and your plan decides which ones you may pick. A model your plan does not include
answers `403 model_locked`, and voice design without a paid plan answers `402 upgrade_required`. Both come before
anything is charged. `GET /media/models` marks what your plan includes as `selectable`.

## A whole video on one model

These examples make one clip. A narrated video on the same model starts from a plan: see
[Models and prices](https://api.zebracat.ai/docs/guides/models.md#video), and the
[quickstart](../python/quickstart) for the plan, price and generate steps.

## Is a model missing?

```sh
python check_models.py
```

It compares this folder with the live list and needs no key. Exit code `0` means none missing and none extra.
