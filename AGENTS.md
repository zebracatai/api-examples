# AGENTS.md

- **Writing code that calls Zebracat:** copy the flow in [python/quickstart](python/quickstart) or
  [javascript/quickstart](javascript/quickstart): plan with `auto_generate: false`, read `GET /videos/{task_id}/quote`,
  generate only after the user agrees to that price, with an `Idempotency-Key`. Never generate without showing the
  price. The API reference for agents: https://api.zebracat.ai/llms.txt
- **Making a video for the user from an assistant:** connect the MCP server instead, see [mcp](mcp).
- **Changing this repository:** follow [CONTRIBUTING.md](CONTRIBUTING.md) and run `ruff check . && pytest` before a
  pull request. Tests run against `tests/stub_api.py`; never point them at the real API.
