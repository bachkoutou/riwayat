// A local run of the app on this computer, without Cloudflare's tools: the same Worker code, with D1 stood in for
// by a SQLite file and R2 by a folder, both in data/app/dev/ (git-ignored). Login is skipped: DEV_EMAIL names you.
// Usage: node dev/server.js [EMAIL] [--wifi]  → http://localhost:8787; with --wifi, also the computer's Wi-Fi address
// (for a phone at home: anyone on that Wi-Fi could then open it, so only while trying it).
import { createServer } from "node:http";
import { mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { createHandler } from "../src/worker.js";
import { fakeD1 } from "../test/fakes.js";

const root = new URL("..", import.meta.url).pathname;
const data = join(root, "..", "data", "app", "dev");
await mkdir(join(data, "r2"), { recursive: true });
const args = process.argv.slice(2);
const email = args.find((a) => a.includes("@")) || "you@example.org";
const host = args.includes("--wifi") ? "0.0.0.0" : "127.0.0.1";
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".webmanifest": "application/manifest+json",
  ".mp3": "audio/mpeg" };
const file = (key) => join(data, "r2", encodeURIComponent(key));
const env = {
  DEV_EMAIL: email, ADMINS: email, DB: fakeD1(join(data, "dev.sqlite")),
  REC: {
    put: async (key, body, opts) => writeFile(file(key), new Uint8Array(await new Response(body).arrayBuffer())),
    get: async (key) => { try { return { body: await readFile(file(key)) }; } catch { return null; } },
    delete: async (keys) => { for (const k of [].concat(keys)) await rm(file(k), { force: true }); },
  },
  ASSETS: {
    fetch: async (req) => {
      let path = decodeURIComponent(new URL(req.url).pathname);
      if (path.endsWith("/")) path += "index.html";
      const full = normalize(join(root, "public", path));
      if (!full.startsWith(join(root, "public"))) return new Response("no", { status: 403 });
      try {
        const body = await readFile(full);
        return new Response(body, { headers: { "Content-Type": TYPES[extname(full)] || "application/octet-stream" } });
      } catch { return new Response("not found", { status: 404 }); }
    },
  },
};
const handle = createHandler();
createServer(async (req, res) => {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  const body = ["GET", "HEAD"].includes(req.method) ? undefined : Buffer.concat(chunks);
  const r = await handle(new Request(`http://${req.headers.host}${req.url}`, { method: req.method, headers: req.headers, body }), env);
  res.writeHead(r.status, Object.fromEntries(r.headers));
  res.end(Buffer.from(await r.arrayBuffer()));
}).listen(8787, host, () => console.log(`http://localhost:8787 as ${email} (data in ${data})`));
