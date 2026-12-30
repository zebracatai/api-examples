# Changelog

## Unreleased

- CLI quickstart: works with your Zebracat account (`zebracat login`) as well as with an API key.
- Docs: which examples take an account sign-in, which take only a key, and what each spends.
- Python, JavaScript, cURL and CLI quickstarts: plan a video, show its exact price, generate only within `--max-usd`.
- One example per model in `models/`, each with its price from `dry_run`, and `models/check_models.py` to compare them
  with the live list.
- Webhook receivers in Python and Node that verify the timestamped signature and skip repeated deliveries.
- MCP quick-start: Claude, ChatGPT, Claude Code, Cursor, VS Code and Codex, and `mcp/list_tools.py`.
- Docs: authentication, what a call costs, errors.
- The n8n workflows moved to [zebracatai/n8n-workflows](https://github.com/zebracatai/n8n-workflows).
- CI: ruff, syntax checks, shellcheck, tests against a local API stand-in, gitleaks.
