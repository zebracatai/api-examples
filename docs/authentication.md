# Authentication

| Example | Your Zebracat account (spends plan credits) | API key (spends the API dollar balance) |
|---|---|---|
| [CLI](../cli/quickstart) | `zebracat login` | `ZEBRACAT_API_KEY` |
| [MCP](../mcp) | the client opens the sign-in | a header |
| [Python](../python/quickstart), [JavaScript](../javascript/quickstart), [models](../models) | no: SDK 0.3.0, which they pin, has no account sign-in | `ZEBRACAT_API_KEY` |
| [cURL](../curl/quickstart) | no: plain HTTP has no browser step | `ZEBRACAT_API_KEY` |

You type your username and password only on the Zebracat web page. No example asks for them.

## API key

The key goes in the `X-API-KEY` header to `https://api.zebracat.ai/api/v1/public`. The SDKs and the CLI read it from
`ZEBRACAT_API_KEY`.

1. Sign in at https://studio.zebracat.ai/developers and create a key (`sk-…`).
2. `export ZEBRACAT_API_KEY=sk-...`, or copy [.env.example](../.env.example) to `.env` for your own tooling. The
   examples never take the key as an argument and never print it.
3. Check it, for free: `curl -sS https://api.zebracat.ai/api/v1/public/account -H "X-API-KEY: $ZEBRACAT_API_KEY"`.

What to know about keys:

- A key pays from the account's **API dollar balance**, which is separate from plan credits. Top it up on the same
  page.
- A key never expires on its own. Keep it on a server; never ship it in a browser bundle or a mobile app.
- A key cannot create or delete other keys, so a leaked key cannot lock you out. Delete it on the Developers page.
- Each key can have an hourly and a daily limit in dollars. Past one, its paid calls answer
  `429 spend_limit_exceeded` and reads keep working.

Building an app that acts for other Zebracat users, or an MCP client? Use OAuth 2.1 instead: the user signs in and
their plan credits pay. Assistants such as Claude, ChatGPT and Cursor do this for you, see [../mcp](../mcp).

Full guide: https://api.zebracat.ai/docs/guides/auth-and-billing.md
