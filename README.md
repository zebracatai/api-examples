# Zebracat API examples

Working programs that make an AI video with the [Zebracat](https://www.zebracat.ai) API: a prompt, script or article
in, a finished MP4 with visuals, narration and captions out. Python, JavaScript, plain HTTP (cURL) and the command
line, plus webhook receivers and an MCP quick-start for AI assistants. Every example shows the
price first, and generates only when you say how much it may cost.

| Folder | Uses | Run it |
|---|---|---|
| [python/quickstart](python/quickstart) | the Python SDK, [`zebracat`](https://pypi.org/project/zebracat/) | `python quickstart.py "your idea"` |
| [javascript/quickstart](javascript/quickstart) | the Node SDK, [`@zebracat/sdk`](https://www.npmjs.com/package/@zebracat/sdk) | `node quickstart.mjs "your idea"` |
| [curl/quickstart](curl/quickstart) | plain HTTP with curl and jq | `./quickstart.sh "your idea"` |
| [cli/quickstart](cli/quickstart) | the [Zebracat CLI](https://github.com/zebracatai/zebracat-cli) | `./quickstart.sh "your idea"` |
| [webhooks](webhooks) | a signed event when a video is done, in Python or Node | `python receiver.py` |
| [models](models) | one Python program per video, image, voice and music model | `python kling-video-3-pro.py` |
| [mcp](mcp) | Claude, ChatGPT, Cursor, VS Code, Codex | paste one line or one JSON block |

No-code instead? The [n8n workflows](https://github.com/zebracatai/n8n-workflows) make videos from Google Sheets,
RSS feeds and a form, with the same price-first rule.

## Sign in

Every quickstart takes an API key. The [CLI](cli/quickstart) and [MCP](mcp) examples also take your Zebracat account,
which spends your plan's credits: run `zebracat login`, or let the assistant open the sign-in.

1. Create an API key at https://studio.zebracat.ai/developers. API keys pay from the API dollar balance.
2. Put it in your environment. The examples never take a key as an argument and never print it.

   ```sh
   export ZEBRACAT_API_KEY=sk-...
   ```

## How every quickstart works

1. `--estimate` asks for a price estimate (`dry_run`). It creates nothing and spends nothing.
2. Without `--max-usd`, the example plans the video (`POST /api/v1/public/videos` with `auto_generate: false`),
   waits for the plan, prints its exact price (`GET /videos/{task_id}/quote`) and stops. Planning is free.
3. With `--task-id <id> --max-usd <dollars>`, it generates that plan only when the dollar price is known, your
   balance covers it, and it is at or under your limit. Then it waits and saves the MP4.

```sh
python quickstart.py "Three morning habits that make the day easier"
# Planning video 6f1c2d3e… …
# Price: $30.00 (150 credits, plan). 30 seconds of AI video at the balanced quality.
# Balance: 40.0 in the api_dollar pool; enough: yes
# Read or change the plan: https://studio.zebracat.ai/storyboard/…
# Nothing was spent. To generate: python quickstart.py --task-id 6f1c2d3e… --max-usd <dollars>

python quickstart.py --task-id 6f1c2d3e… --max-usd 30.00
```

The output above comes from the test stand-in and shows the shape only. Your price comes from your own plan.

Generate sends an Idempotency-Key made from the task and the plan revision, so running the same command twice
does not pay twice. Exit codes are the same in every example: `0` done or stopped before spending, `1` API error,
`2` not generated (price unknown, balance too low or over your limit), `3` the plan asks you a question.

More: [authentication](docs/authentication.md), [what a call costs](docs/billing.md), [errors](docs/errors.md),
and the API reference at https://api.zebracat.ai/docs (for agents: https://api.zebracat.ai/llms.txt).

## One example per model

One API dollar balance pays for every model. Each program prints the price of its request and stops; it makes the
file only with `--max-usd`. [How they work, and what your plan changes](models).

| Kind | Model | Good for | Example |
|---|---|---|---|
| video | MiniMax H3 Max | Lifelike people who talk | [minimax-h3-max.py](models/minimax-h3-max.py) |
| video | Gemini Omni Flash 1.1 | Everyday scenes with natural sound | [gemini-omni-flash-1.1.py](models/gemini-omni-flash-1.1.py) |
| video | Grok Imagine 1.5 | Fast cuts and talking scenes with their own sound | [grok-imagine-1.5.py](models/grok-imagine-1.5.py) |
| video | Kling 3.0 Pro | Cinematic, stylized hero shots | [kling-video-3-pro.py](models/kling-video-3-pro.py) |
| video | Happy Horse | Everyday b-roll and establishing shots | [happyhorse-1.0.py](models/happyhorse-1.0.py) |
| video | Kling 3.0 Standard | Stylized b-roll | [kling-video-3-standard.py](models/kling-video-3-standard.py) |
| video | Seedance 2.0 Mini | Action b-roll | [seedance-2.0-mini.py](models/seedance-2.0-mini.py) |
| video | HappyHorse 1.1 | Everyday b-roll that follows your reference pictures (add `refs`) | [happyhorse-1.1.py](models/happyhorse-1.1.py) |
| video | MiniMax H3 Max Turbo | Lifelike talking people, filmed faster than on H3 Max | [minimax-h3-max-turbo.py](models/minimax-h3-max-turbo.py) |
| video | HappyWan | Everyday scenes at 480p, also from one start frame (add it as `refs`) | [happy-wan.py](models/happy-wan.py) |
| video | Muse Video 2 | Everyday scenes with their own sound at 720p, also from your pictures (add `refs`) | [muse-video-2.py](models/muse-video-2.py) |
| video | Seedance 2.0 Fast | Action and stylized motion, faster than Seedance 2.0 | [seedance-2.0-fast.py](models/seedance-2.0-fast.py) |
| video | FLUX 3 Video | Long, held shots with rich detail | [flux-3-video.py](models/flux-3-video.py) |
| video | Seedance 2.5 | Multi-shot action with real physics, and long clips | [seedance-2.5.py](models/seedance-2.5.py) |
| video | Seedance 2.0 | Complex action and physics in sharp detail | [seedance-2.0.py](models/seedance-2.0.py) |
| image | Nano Banana 2 Lite | Detailed pictures, also drawn from up to 4 of yours (add `refs`) | [nano-banana-2-lite.py](models/nano-banana-2-lite.py) |
| image | FLUX.2 klein | Quick drafts and simple pictures, on every plan | [flux-2-klein.py](models/flux-2-klein.py) |
| voice | Voice design | A new narrator voice from a description, with 3 candidates to choose from | [voice-design-1.py](models/voice-design-1.py) |
| music | ElevenLabs Music | An original music track, with or without vocals | [elevenlabs-music.py](models/elevenlabs-music.py) |
| sound effect | ElevenLabs Sound Effects v2 | One sound effect from a description | [elevenlabs-sound-effects-v2.py](models/elevenlabs-sound-effects-v2.py) |

## Legacy routes

`/v1/video/idea`, `/v1/video/blog`, `/v1/video/script`, `/v1/video/status` and the other `/video/*` creators from
older guides still answer, and they are legacy. New code should use `POST /videos` as these examples do. The
[migration guide](https://api.zebracat.ai/docs/guides/migrating-to-v2.md) maps each old call to the new one.

## Checks

CI runs on every push and pull request: ruff, a syntax check of every example, shellcheck, the tests and gitleaks.
The tests run each example against a local stand-in for the API ([tests/stub_api.py](tests/stub_api.py)), including
an over-the-limit run that must not generate, a forged webhook that must be refused, and the MCP tool listing. CI
never calls Zebracat and never spends anything.

```sh
pip install -r python/quickstart/requirements.txt pytest ruff
(cd javascript/quickstart && npm ci)
npm install -g @zebracat/cli
pytest
```

## More

- Agent skills for Claude Code, Cursor, Codex and Gemini CLI: [zebracatai/skills](https://github.com/zebracatai/skills)
- SDKs: [zebracat-python](https://github.com/zebracatai/zebracat-python), [zebracat-node](https://github.com/zebracatai/zebracat-node)
- n8n workflows: [zebracatai/n8n-workflows](https://github.com/zebracatai/n8n-workflows)

Questions about the API or these examples: support@zebracat.ai. Security problems: [SECURITY.md](SECURITY.md).

MIT licensed.
