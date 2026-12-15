# Connect an AI assistant to Zebracat: MCP

Zebracat runs a remote MCP server at `https://mcp.zebracat.ai/mcp`. Connect it to Claude, ChatGPT, Cursor, VS Code,
Codex or any MCP client and ask for a video in plain words. The assistant plans it, shows you the exact price, and
generates only after you say yes: the paid tools refuse to spend until they are called with `confirmed: true`.

How it signs in decides who pays:

| Sign-in | How | Pays from |
|---|---|---|
| OAuth (the default) | the client opens a Zebracat login the first time | your plan's credits, as in the studio |
| API key | an `X-API-KEY` or `Authorization: Bearer sk-…` header | your API dollar balance |

## Claude (claude.ai, Claude Desktop)

1. Open **Customize → Connectors** (https://claude.ai/customize/connectors).
2. **+ Add → Add custom connector**. Name `Zebracat`, URL `https://mcp.zebracat.ai/mcp`, then **Add**.
3. **Connect**, sign in to Zebracat and approve.
4. In a chat, turn Zebracat on under **+ → Connectors**.

On Team and Enterprise plans an Owner adds it first under **Organization settings → Connectors**.

## ChatGPT

Zebracat is a ChatGPT app: open
https://chatgpt.com/plugins/plugin_asdk_app_6b0861a8721c8191b8894f489ac1f6a7?open_in_app, sign in to Zebracat, then
type `@` in a chat and pick Zebracat.

## Claude Code

```sh
claude mcp add --transport http zebracat https://mcp.zebracat.ai/mcp
```

Run `/mcp` once to sign in. With an API key instead:

```sh
claude mcp add --transport http zebracat https://mcp.zebracat.ai/mcp --header "X-API-KEY: $ZEBRACAT_API_KEY"
```

## Cursor

`~/.cursor/mcp.json` (or `.cursor/mcp.json` in a project):

```json
{
  "mcpServers": {
    "zebracat": { "url": "https://mcp.zebracat.ai/mcp" }
  }
}
```

With an API key, add `"headers": { "X-API-KEY": "sk-your-api-key" }` next to `url`. One-click install: open
https://mcp.zebracat.ai and click **Add to Cursor**.

## VS Code

**Command Palette → MCP: Add Server → HTTP**, URL `https://mcp.zebracat.ai/mcp`. Or open https://mcp.zebracat.ai and
click **Add to VS Code**.

## Codex

```sh
codex mcp add zebracat --url https://mcp.zebracat.ai/mcp
codex mcp login zebracat
```

## Windsurf and other clients

Add a remote (streamable HTTP) server with the URL above; many clients take the same `mcpServers` block as Cursor.
The server speaks protocol versions `2025-11-25`, `2025-06-18`, `2025-03-26` and `2024-11-05`.

## Check a key and list the tools

[list_tools.py](list_tools.py) connects with your API key and lists every tool, marking the ones that can spend, post
or cancel. It sends only `initialize` and `tools/list`, so it is free and creates nothing.

```sh
export ZEBRACAT_API_KEY=sk-...
python list_tools.py
# Connected to zebracat … at https://mcp.zebracat.ai/mcp
# - plan_video: Write a video script
# - generate_video: Generate the video  (asks first: can spend, post or cancel)
# …
```

The tool list is also public as JSON, without a key: https://api.zebracat.ai/api/v1/public/mcp/tools

## Things to ask

| You say | What the assistant does |
|---|---|
| "Make a 30-second vertical video about why octopuses are so smart." | plans it and shows the price; nothing is spent |
| "Looks good, make it." | generates it and gives you the editor link |
| "Make a video that reads this script word for word: …" | plans from your exact words |
| "Turn this article into a Reel: https://…" | plans from the link |
| "Translate this video into Spanish: https://…/promo.mp4" | shows the price, translates on your yes |
| "Post it to my TikTok tomorrow at 9." | shows what it would post, posts on your yes |

## Skills: teach the assistant the whole flow

The [Zebracat skills](https://github.com/zebracatai/skills) add step-by-step instructions on top of this server for
Claude Code, Cursor, Codex, Gemini CLI and OpenClaw: `npx skills add zebracatai/skills`. They are optional; the
server's own instructions already tell the assistant to plan and price first.

Full guide, every tool and its errors: https://api.zebracat.ai/docs/guides/mcp.md
