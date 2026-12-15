// Receives Zebracat webhook events, checks that each one really comes from Zebracat, and prints it.
//
//   export ZEBRACAT_WEBHOOK_SECRET=whsec-...   # from POST /webhooks, or webhook_secret from POST /videos
//   node receiver.mjs --port 8000
//
// Answers 200 to a signed, fresh event (and to one it already handled, so Zebracat stops retrying it) and 401 to
// anything else. No dependencies; put it behind your own HTTPS address.

import { createHmac, timingSafeEqual } from "node:crypto";
import { createServer } from "node:http";

// Refuse a delivery signed more than five minutes ago, so a captured one cannot be replayed later.
const TOLERANCE_S = 300;

export function isFromZebracat(rawBody, headers, secret, now = Date.now() / 1000) {
  const id = headers["x-webhook-id"] ?? "";
  const ts = headers["x-webhook-timestamp"] ?? "";
  const signature = headers["x-webhook-signature-timestamped"] ?? "";
  if (!id || ts === "" || !Number.isInteger(Number(ts)) || !signature) return false;
  const expected = createHmac("sha256", secret).update(`${id}.${ts}.`).update(rawBody).digest("hex");
  const fresh = Math.abs(now - Number(ts)) <= TOLERANCE_S;
  return fresh && expected.length === signature.length && timingSafeEqual(Buffer.from(expected), Buffer.from(signature));
}

function main() {
  const secret = process.env.ZEBRACAT_WEBHOOK_SECRET;
  if (!secret) {
    console.error("Set ZEBRACAT_WEBHOOK_SECRET to the webhook's secret (whsec-...).");
    process.exit(1);
  }
  const portFlag = process.argv.indexOf("--port");
  const port = portFlag > -1 ? Number(process.argv[portFlag + 1]) : 8000;
  const seen = new Set(); // delivery ids already handled; use your database in production

  const server = createServer((req, res) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => {
      const raw = Buffer.concat(chunks);
      if (req.method !== "POST" || !isFromZebracat(raw, req.headers, secret)) {
        res.writeHead(401).end();
        return;
      }
      const id = req.headers["x-webhook-id"];
      if (seen.has(id)) {
        res.writeHead(200).end();
        return;
      }
      seen.add(id);
      const event = JSON.parse(raw.toString("utf8"));
      // Answer within 10 seconds; do slow work (downloading the video) after this.
      res.writeHead(200).end();
      const data = event.data ?? {};
      console.log(JSON.stringify({ event: event.event, task_id: data.task_id ?? null, data }));
    });
  });
  server.listen(port, "127.0.0.1", () => console.log(`Listening on http://127.0.0.1:${server.address().port}`));
}

if (import.meta.url === `file://${process.argv[1]}`) main();
