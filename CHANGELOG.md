# Changelog

## Unreleased

- Python, JavaScript, cURL and CLI quickstarts: plan a video, show its exact price, generate only within `--max-usd`.
- n8n workflow: Google Sheets to Google Drive.
- n8n workflow: RSS articles to short videos, one new article per run, with an optional Slack message.
- n8n workflow: faceless YouTube Shorts from a form, with price approval, a playable preview, and posting only after
  a second approval.
- `tests/n8n_e2e.py`: runs the RSS and Shorts workflows in n8n 3.5.8 against the API stand-in.
- CI: ruff, syntax checks, shellcheck, n8n workflow checks, tests against a local API stand-in.
