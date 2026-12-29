// Make a video from an idea or a blog link with the Zebracat Node SDK, and see its price before anything is spent.
//
//   node quickstart.mjs "Three morning habits that make the day easier"
//   node quickstart.mjs --url https://example.com/blog/post
//   node quickstart.mjs --task-id <task_id> --max-usd 30.00
//
// Without --max-usd it plans the video (free), prints the exact price and stops. With --max-usd it generates only
// when the price is known, the balance covers it and it is at or under your limit, then downloads the MP4.
//
// Exit codes: 0 done (or stopped before spending, as asked), 1 API error, 2 not generated (price, balance or
// limit), 3 the plan has a question for you.

import { writeFile } from "node:fs/promises";
import { parseArgs } from "node:util";
import { APIError, InsufficientFundsError, VideoFailedError, Zebracat } from "@zebracat/sdk";

const BUDGET_STOP = 2;
const NEEDS_ANSWER = 3;

const { values: args, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    url: { type: "string" },
    "task-id": { type: "string" },
    seconds: { type: "string", default: "30" },
    aspect: { type: "string", default: "vertical" },
    language: { type: "string", default: "english" },
    estimate: { type: "boolean", default: false },
    "max-usd": { type: "string" },
    out: { type: "string", default: "video.mp4" },
    help: { type: "boolean", short: "h", default: false },
  },
});
const brief = positionals[0];

if (args.help) {
  console.log(`Usage: node quickstart.mjs [brief] [--url URL] [--task-id ID] [--seconds 30]
       [--aspect vertical|horizontal|square] [--language english] [--estimate] [--max-usd DOLLARS] [--out video.mp4]

  --estimate   price estimate only: creates and spends nothing
  --max-usd    generate only when the exact price is at or under this many dollars`);
  process.exit(0);
}

/** The quote's dollar price in cents, or null when it cannot be trusted as a budget (OAuth pool, or 0 for a paid job). */
function knownCents(quote) {
  if (quote.usd === null || quote.usd === undefined) return null;
  const cents = Math.round(Number(quote.usd) * 100);
  if (!Number.isFinite(cents) || (cents === 0 && quote.credits > 0)) return null;
  return cents;
}

function showQuote(label, quote) {
  const price = quote.usd === null ? "no dollar price" : `$${quote.usd}`;
  console.log(`${label}: ${price} (${quote.credits} credits, ${quote.basis}). ${quote.why}`);
  console.log(`Balance: ${quote.available} in the ${quote.pool} pool; enough: ${quote.sufficient ? "yes" : "no"}`);
}

function createRequest() {
  const options = { seconds: Number(args.seconds), aspect: args.aspect, language: args.language };
  return args.url ? { brief: args.url, input_kind: "url", options } : { brief, options };
}

async function saveVideo(url, path) {
  const answer = await fetch(url);
  if (!answer.ok) throw new Error(`Download failed: HTTP ${answer.status} for ${url}`);
  const bytes = new Uint8Array(await answer.arrayBuffer());
  await writeFile(path, bytes);
  if (new TextDecoder().decode(bytes.subarray(4, 8)) !== "ftyp") {
    throw new Error(`${path} was saved but is not an MP4; open ${url} to check it.`);
  }
  console.log(`Saved ${path} (${bytes.length} bytes)`);
}

async function main() {
  if (!brief && !args.url && !args["task-id"]) {
    console.error("Give a brief, --url or --task-id.");
    return 1;
  }
  const client = new Zebracat(); // reads ZEBRACAT_API_KEY (and ZEBRACAT_BASE_URL, if set)

  if (args.estimate) {
    const answer = await client.createVideo({ ...createRequest(), auto_generate: false, dry_run: true });
    showQuote("Estimate", answer.quote);
    console.log("Nothing was created or spent.");
    return 0;
  }

  let taskId = args["task-id"];
  if (!taskId) {
    // Planning is free. The SDK sends an Idempotency-Key, so its own retries never start a second plan.
    const started = await client.createVideo({ ...createRequest(), auto_generate: false });
    taskId = started.task_id;
    console.log(`Planning video ${taskId} …`);
  }

  let video = await client.waitForVideo(taskId);
  if (video.phase === "needs_input") {
    const { question } = video;
    console.log(`The plan asks: ${question.question}`);
    for (const option of question.options ?? []) console.log(`  ${option.value}: ${option.label}`);
    console.log(`Answer with client.answerVideoQuestion("${taskId}", { question_id: "${question.id}", answer: "…" })`);
    return NEEDS_ANSWER;
  }
  if (video.phase === "completed") {
    await saveVideo(video.video_url, args.out);
    return 0;
  }

  const { rev } = await client.getVideoPlan(taskId);
  const quote = await client.quoteVideo(taskId);
  showQuote("Price", quote);
  if (video.editor_url) console.log(`Read or change the plan: ${video.editor_url}`);

  if (args["max-usd"] === undefined) {
    console.log(`Nothing was spent. To generate: node quickstart.mjs --task-id ${taskId} --max-usd <dollars>`);
    return 0;
  }
  const cents = knownCents(quote);
  if (cents === null) {
    console.log("Not generated: the dollar price is unknown, so it cannot be checked against --max-usd.");
    return BUDGET_STOP;
  }
  if (!quote.sufficient) {
    console.log("Not generated: your API balance does not cover it. Top up at https://studio.zebracat.ai/developers");
    return BUDGET_STOP;
  }
  if (cents > Math.round(Number(args["max-usd"]) * 100)) {
    console.log(`Not generated: $${quote.usd} is over your limit of $${args["max-usd"]}.`);
    return BUDGET_STOP;
  }

  // Generate spends. rev makes it film exactly the plan priced above (409 if it changed since); the key makes a
  // retry of this line safe.
  await client.generateVideo(taskId, { rev }, { idempotencyKey: `generate-${taskId}-${rev}` });
  console.log(`Generating for $${quote.usd} …`);
  video = await client.waitForVideo(taskId);
  await saveVideo(video.video_url, args.out);
  return 0;
}

try {
  process.exitCode = await main();
} catch (err) {
  if (err instanceof InsufficientFundsError) {
    console.error(`Not generated: ${err.message} Top up: ${err.topupUrl}`);
    process.exitCode = BUDGET_STOP;
  } else if (err instanceof VideoFailedError) {
    console.error(`The video stopped: ${err.message}`);
    process.exitCode = 1;
  } else if (err instanceof APIError) {
    console.error(`Zebracat API error: ${err.message}`);
    process.exitCode = 1;
  } else {
    throw err;
  }
}
