// Stand-ins for Cloudflare's D1 (on Node's own SQLite) and R2 (a map), and an Access login signed with a test key.
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";

export function fakeD1(path = ":memory:") {
  const db = new DatabaseSync(path);
  db.exec("PRAGMA foreign_keys = ON;");
  const fresh = !db.prepare("SELECT 1 FROM sqlite_master WHERE name = 'people'").get();
  if (fresh) db.exec(readFileSync(new URL("../migrations/0001_init.sql", import.meta.url), "utf8"));
  const stmt = (sql, args = []) => ({
    bind: (...a) => stmt(sql, a),
    first: async () => db.prepare(sql).get(...args) ?? null,
    all: async () => ({ results: db.prepare(sql).all(...args) }),
    run: async () => {
      const r = db.prepare(sql).run(...args);
      return { meta: { changes: Number(r.changes), last_row_id: Number(r.lastInsertRowid) } };
    },
  });
  return { prepare: (sql) => stmt(sql), batch: async (list) => Promise.all(list.map((s) => s.run())), raw: db };
}

export function fakeR2() {
  const objects = new Map();
  return {
    objects,
    put: async (key, body, opts = {}) => {
      const bytes = new Uint8Array(await new Response(body).arrayBuffer());
      objects.set(key, { bytes, httpMetadata: opts.httpMetadata ?? {} });
    },
    get: async (key) => {
      const o = objects.get(key);
      return o ? { body: new Blob([o.bytes]).stream(), httpMetadata: o.httpMetadata, size: o.bytes.length } : null;
    },
    delete: async (keys) => {
      for (const k of [].concat(keys)) objects.delete(k);
    },
  };
}

const b64url = (bytes) => Buffer.from(bytes).toString("base64url");

export async function accessKeys() {
  const pair = await crypto.subtle.generateKey(
    { name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" },
    true, ["sign", "verify"]);
  const jwk = { ...(await crypto.subtle.exportKey("jwk", pair.publicKey)), kid: "test-kid", alg: "RS256" };
  const sign = async (claims, kid = "test-kid") => {
    const head = b64url(JSON.stringify({ alg: "RS256", kid, typ: "JWT" }));
    const body = b64url(JSON.stringify(claims));
    const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", pair.privateKey, new TextEncoder().encode(`${head}.${body}`));
    return `${head}.${body}.${b64url(new Uint8Array(sig))}`;
  };
  return { keys: [jwk], sign };
}
