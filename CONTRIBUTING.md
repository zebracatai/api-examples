# Contributing

Fixes and new examples are welcome. An example belongs here when someone can run it with only a Zebracat account
or an API key, and it cannot spend money they did not agree to.

## The rules every example follows

- Read the key from `ZEBRACAT_API_KEY`. Never take it as an argument, print it or log it. Never ask for a password.
- Where the tool has an account sign-in (`zebracat login`), accept it as well as a key.
- Call the public API (`https://api.zebracat.ai/api/v1/public/…`) and `POST /videos`. Do not use the legacy
  `/v1/video/*` creators.
- Plan with `auto_generate: false`, read the quote, and generate only within a limit the user passes. Treat an unknown
  dollar price as a reason to stop. Send an `Idempotency-Key` on Generate.
- Keep the exit codes: `0` done or stopped before spending, `1` API error, `2` not generated, `3` the plan asks a
  question.
- One model, one file in [models](models): the price comes from `dry_run`, never from the file. Run
  `python models/check_models.py` to compare the folder with the live list.
- Add a test that runs the example against [tests/stub_api.py](tests/stub_api.py), including a run that must not
  generate. CI never calls Zebracat.
- Give it a README: what it makes, what you need, the command, what it costs, the output.

## Before a pull request

```sh
pip install -r python/quickstart/requirements.txt pytest ruff
(cd javascript/quickstart && npm ci)
ruff check . && ruff format --check .
pytest
```

CI runs the same, plus shellcheck and gitleaks over the history.
