// The correction app's Worker (spec: docs/specs/2026-12-03-correction-app.md §7).
// Every request, the app's files included, must carry a valid Cloudflare Access login. Nothing is stored about a
// person before they accept the consent screen. No analytics, and nothing personal is logged.

export const CONSENT_VERSION = "consent-v2";
const JOBS = new Set(["check", "riwayat", "record", "question", "taqlil"]);
const KINDS = new Set(["test", "voice", "taqlil"]); // taqlil: an ayah read with taqlil or with a plain fath (taqlil.json)
const AUDIO = { "audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/aac": "aac", "audio/mpeg": "mp3", "audio/wav": "wav" };
const MAX_AUDIO = 20 * 1024 * 1024; // ≈ 10 minutes of AAC at 256 kbps
const MAX_BATCH = 200;
const RIWAYAT = ["warsh", "qaloon"]; // the riwayat a person may work on (spec: Qalun in the app)
const MAX_BYTES_PER_PERSON = 500 * 1024 * 1024; // the ceiling per person (≈ 8 to 25 hours of recitation)

class HttpError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}
const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });
const nowIso = () => new Date().toISOString();

// ---------------------------------------------------------------------------------------------- the Access login

const fromB64url = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));

let cachedKeys = null; // { at, keys }
async function fetchKeys(team) {
  if (cachedKeys && Date.now() - cachedKeys.at < 3600_000) return cachedKeys.keys;
  const res = await fetch(`https://${team}/cdn-cgi/access/certs`);
  if (!res.ok) throw new HttpError(503, "access certs unavailable");
  cachedKeys = { at: Date.now(), keys: (await res.json()).keys };
  return cachedKeys.keys;
}

async function verifyAccess(token, env, getKeys) {
  const parts = (token || "").split(".");
  if (parts.length !== 3) return null;
  try {
    const head = JSON.parse(new TextDecoder().decode(fromB64url(parts[0])));
    const claims = JSON.parse(new TextDecoder().decode(fromB64url(parts[1])));
    if (head.alg !== "RS256") return null;
    const jwk = (await getKeys(env.ACCESS_TEAM)).find((k) => k.kid === head.kid);
    if (!jwk) return null;
    const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, fromB64url(parts[2]),
      new TextEncoder().encode(`${parts[0]}.${parts[1]}`));
    const aud = [].concat(claims.aud ?? []);
    if (!ok || !aud.includes(env.ACCESS_AUD) || claims.iss !== `https://${env.ACCESS_TEAM}`) return null;
    if (!(claims.exp > Date.now() / 1000) || typeof claims.email !== "string") return null;
    return claims.email.toLowerCase();
  } catch {
    return null;
  }
}

// ---------------------------------------------------------------------------------------------------- the data

const person = (env, email) => env.DB.prepare("SELECT * FROM people WHERE email = ?").bind(email).first();
const latestConsent = (env, id) =>
  env.DB.prepare("SELECT * FROM consents WHERE person_id = ? ORDER BY id DESC LIMIT 1").bind(id).first();

async function deleteData(env, personId, what) {
  const recs = (await env.DB.prepare("SELECT r2_key FROM recordings WHERE person_id = ?").bind(personId).all()).results;
  if (recs.length) await env.REC.delete(recs.map((r) => r.r2_key));
  const stmts = [env.DB.prepare("UPDATE answers SET voice_id = NULL WHERE person_id = ?").bind(personId),
    env.DB.prepare("DELETE FROM recordings WHERE person_id = ?").bind(personId)];
  if (what === "all") {
    for (const t of ["answers", "consents"]) stmts.push(env.DB.prepare(`DELETE FROM ${t} WHERE person_id = ?`).bind(personId));
    stmts.push(env.DB.prepare("DELETE FROM people WHERE id = ?").bind(personId));
  }
  await env.DB.batch(stmts);
}

const parseValue = (a) => {
  try { return { ...a, value: JSON.parse(a.value) }; } catch { return a; }
};

// --------------------------------------------------------------------------------------------------- the routes

async function readJson(request) {
  try { return await request.json(); } catch { throw new HttpError(400, "bad json"); }
}

function checkText(v, max) {
  if (typeof v !== "string" || v.length > max) throw new HttpError(400, "bad field");
  return v;
}

async function api(request, env, email, url) {
  const path = url.pathname, method = request.method;
  const admin = (env.ADMINS || "").toLowerCase().split(",").map((s) => s.trim()).includes(email);
  if (method !== "GET" && request.headers.get("X-Requested-With") !== "riwayat") throw new HttpError(403, "missing app header");
  const me = await person(env, email);
  const consent = me ? await latestConsent(env, me.id) : null;

  if (path === "/api/me" && method === "GET") {
    const out = { email, admin, consent: null, consentVersion: CONSENT_VERSION };
    if (me && consent) {
      out.name = me.name;
      out.riwayat = me.riwayat.split(",");
      out.consent = { version: consent.version, training: !!consent.training, publish: !!consent.publish, credit: !!consent.credit, at: consent.created_at };
    }
    return json(out);
  }

  if (path === "/api/consent" && method === "POST") {
    const b = await readJson(request);
    if (b.version !== CONSENT_VERSION) throw new HttpError(400, "unknown consent version");
    const name = checkText(b.name ?? "", 100);
    let id = me?.id;
    if (!id) {
      id = (await env.DB.prepare("INSERT INTO people (email, name, created_at) VALUES (?, ?, ?)").bind(email, name, nowIso()).run()).meta.last_row_id;
    } else {
      await env.DB.prepare("UPDATE people SET name = ? WHERE id = ?").bind(name, id).run();
    }
    await env.DB.prepare("INSERT INTO consents (person_id, version, training, publish, credit, created_at) VALUES (?, ?, ?, ?, ?, ?)")
      .bind(id, b.version, b.training ? 1 : 0, b.publish ? 1 : 0, b.credit ? 1 : 0, nowIso()).run();
    return json({ ok: true });
  }

  if (path.startsWith("/api/admin/")) return adminApi(request, env, admin, path, method);

  if (path.startsWith("/api/recordings/") && method === "GET") {
    const id = Number(path.split("/").pop());
    const row = await env.DB.prepare("SELECT * FROM recordings WHERE id = ?").bind(id).first();
    if (!row || (!admin && row.person_id !== me?.id)) throw new HttpError(404, "not found");
    const obj = await env.REC.get(row.r2_key);
    if (!obj) throw new HttpError(404, "not found");
    return new Response(obj.body, { headers: { "Content-Type": row.mime, "Cache-Control": "private, no-store" } });
  }

  // A person deletes one of their own recordings (file and row; answers no longer point to it), consent or not.
  if (path.startsWith("/api/recordings/") && method === "DELETE") {
    const id = Number(path.split("/").pop());
    const row = me && await env.DB.prepare("SELECT * FROM recordings WHERE id = ? AND person_id = ?").bind(id, me.id).first();
    if (!row) throw new HttpError(404, "not found");
    await env.REC.delete(row.r2_key);
    await env.DB.batch([
      env.DB.prepare("UPDATE answers SET voice_id = NULL WHERE voice_id = ?").bind(id),
      env.DB.prepare("DELETE FROM recordings WHERE id = ?").bind(id)]);
    return json({ ok: true });
  }

  if (!me || !consent) throw new HttpError(403, "consent first");

  if (path === "/api/riwayat" && method === "POST") {
    const r = (await readJson(request)).riwayat;
    if (!Array.isArray(r) || !r.length || new Set(r).size !== r.length || !r.every((x) => RIWAYAT.includes(x))) {
      throw new HttpError(400, "bad riwayat");
    }
    await env.DB.prepare("UPDATE people SET riwayat = ? WHERE id = ?").bind(RIWAYAT.filter((x) => r.includes(x)).join(","), me.id).run();
    return json({ ok: true });
  }

  if (path === "/api/answers" && method === "POST") {
    const items = (await readJson(request)).items;
    if (!Array.isArray(items) || items.length > MAX_BATCH) throw new HttpError(400, "bad items");
    const stmts = items.map((a) => {
      if (!JOBS.has(a.job)) throw new HttpError(400, "unknown job");
      const value = JSON.stringify(a.value ?? null);
      if (value.length > 2000) throw new HttpError(400, "value too long");
      const voice = a.voice_id == null ? null : Number(a.voice_id);
      return env.DB.prepare(`INSERT INTO answers (person_id, job, item, value, note, voice_id, content_version, client_id, created_at)
        SELECT ?, ?, ?, ?, ?, ?, ?, ?, ? WHERE ? IS NULL OR EXISTS (SELECT 1 FROM recordings WHERE id = ? AND person_id = ?)
        ON CONFLICT (person_id, client_id) DO NOTHING`)
        .bind(me.id, a.job, checkText(a.item, 100), value, checkText(a.note ?? "", 5000), voice,
          checkText(a.content_version, 40), checkText(a.client_id, 64), nowIso(), voice, voice, me.id);
    });
    if (stmts.length) await env.DB.batch(stmts);
    return json({ ok: true, stored: stmts.length });
  }

  if (path === "/api/answers/mine" && method === "GET") {
    const rows = (await env.DB.prepare(`SELECT a.job, a.item, a.value, a.note, a.voice_id, a.content_version, a.created_at
      FROM answers a JOIN (SELECT job, item, MAX(id) AS id FROM answers WHERE person_id = ? GROUP BY job, item) l ON a.id = l.id`)
      .bind(me.id).all()).results;
    return json({ answers: rows.map(parseValue) });
  }

  if (path === "/api/recordings" && method === "POST") {
    if (!consent.training) throw new HttpError(403, "no consent to record");
    const type = (request.headers.get("Content-Type") || "").split(";")[0].trim();
    if (!AUDIO[type]) throw new HttpError(415, "not audio");
    const q = url.searchParams;
    const kind = q.get("kind");
    if (!KINDS.has(kind)) throw new HttpError(400, "unknown kind");
    const item = checkText(q.get("item") ?? "", 100), clientId = checkText(q.get("client_id") ?? "", 64);
    const version = checkText(q.get("content_version") ?? "", 40);
    if (!item || !clientId) throw new HttpError(400, "missing field");
    const declared = Number(request.headers.get("Content-Length") || 0);
    if (declared > MAX_AUDIO) throw new HttpError(413, "too large");
    const again = await env.DB.prepare("SELECT id FROM recordings WHERE person_id = ? AND client_id = ?").bind(me.id, clientId).first();
    if (again) return json({ ok: true, id: again.id });
    const bytes = new Uint8Array(await request.arrayBuffer());
    if (bytes.length > MAX_AUDIO) throw new HttpError(413, "too large");
    if (!bytes.length) throw new HttpError(400, "empty");
    // A new take of the same passage (or voice note on the same word) replaces the previous one, so storage stays
    // at one take per item; past the ceiling per person, new recordings are refused.
    const old = (await env.DB.prepare("SELECT id, r2_key, size FROM recordings WHERE person_id = ? AND kind = ? AND item = ?")
      .bind(me.id, kind, item).all()).results;
    const used = (await env.DB.prepare("SELECT COALESCE(SUM(size), 0) AS n FROM recordings WHERE person_id = ?").bind(me.id).first()).n;
    const limit = Number(env.MAX_BYTES_PER_PERSON) || MAX_BYTES_PER_PERSON;
    if (used - old.reduce((t, o) => t + o.size, 0) + bytes.length > limit) throw new HttpError(507, "quota");
    const key = `rec/${me.id}/${crypto.randomUUID()}.${AUDIO[type]}`;
    await env.REC.put(key, bytes, { httpMetadata: { contentType: type } });
    const r = await env.DB.prepare(`INSERT INTO recordings (person_id, kind, item, r2_key, mime, size, duration, content_version, client_id, created_at)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`)
      .bind(me.id, kind, item, key, type, bytes.length, Number(q.get("duration")) || 0, version, clientId, nowIso()).run();
    if (old.length) {
      const ids = old.map((o) => o.id), marks = ids.map(() => "?").join(",");
      await env.DB.batch([
        env.DB.prepare(`UPDATE answers SET voice_id = NULL WHERE voice_id IN (${marks})`).bind(...ids),
        env.DB.prepare(`DELETE FROM recordings WHERE id IN (${marks})`).bind(...ids),
      ]);
      await env.REC.delete(old.map((o) => o.r2_key));
    }
    return json({ ok: true, id: r.meta.last_row_id });
  }

  if (path === "/api/recordings/mine" && method === "GET") {
    const rows = (await env.DB.prepare("SELECT id, kind, item, size, duration, created_at FROM recordings WHERE person_id = ? ORDER BY id")
      .bind(me.id).all()).results;
    return json({ recordings: rows });
  }

  if (path === "/api/withdraw" && method === "POST") {
    const what = (await readJson(request)).what;
    if (what !== "recordings" && what !== "all") throw new HttpError(400, "bad what");
    await deleteData(env, me.id, what);
    return json({ ok: true });
  }

  throw new HttpError(404, "not found");
}

async function adminApi(request, env, admin, path, method) {
  if (!admin) throw new HttpError(403, "admins only");
  if (path === "/api/admin/progress" && method === "GET") {
    const people = (await env.DB.prepare("SELECT id, email, name, riwayat, created_at FROM people ORDER BY id").all()).results;
    const counts = (await env.DB.prepare(`SELECT person_id, job, COUNT(DISTINCT item) AS n FROM answers GROUP BY person_id, job`).all()).results;
    const recs = (await env.DB.prepare("SELECT person_id, COUNT(*) AS n FROM recordings GROUP BY person_id").all()).results;
    for (const p of people) {
      p.answers = Object.fromEntries(counts.filter((c) => c.person_id === p.id).map((c) => [c.job, c.n]));
      p.recordings = recs.find((r) => r.person_id === p.id)?.n ?? 0;
      p.consent = await latestConsent(env, p.id);
    }
    return json({ people });
  }
  if (path === "/api/admin/export" && method === "GET") {
    const people = (await env.DB.prepare("SELECT id, email, name, riwayat, created_at FROM people ORDER BY id").all()).results;
    for (const p of people) p.consent = await latestConsent(env, p.id);
    const answers = (await env.DB.prepare("SELECT * FROM answers ORDER BY id").all()).results.map(parseValue);
    const recordings = (await env.DB.prepare("SELECT * FROM recordings ORDER BY id").all()).results;
    return json({ exported_at: nowIso(), consentVersion: CONSENT_VERSION, people, answers, recordings });
  }
  if (path === "/api/admin/delete" && method === "POST") {
    const b = await readJson(request);
    if (b.what !== "recordings" && b.what !== "all") throw new HttpError(400, "bad what");
    await deleteData(env, Number(b.person), b.what);
    return json({ ok: true });
  }
  throw new HttpError(404, "not found");
}

// ----------------------------------------------------------------------------------------------------- handler

// A local run (wrangler dev) on this computer or the home Wi-Fi: the only place DEV_EMAIL is honoured, so the
// setting does nothing if it is ever deployed by mistake.
const isLocal = (host) => host === "localhost" || /^(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host);

export function createHandler({ getKeys = fetchKeys } = {}) {
  return async (request, env) => {
    const url = new URL(request.url);
    try {
      const email = env.DEV_EMAIL && isLocal(url.hostname)
        ? env.DEV_EMAIL.toLowerCase()
        : await verifyAccess(request.headers.get("Cf-Access-Jwt-Assertion"), env, getKeys);
      if (!email) throw new HttpError(401, "login required");
      if (url.pathname.startsWith("/api/")) return await api(request, env, email, url);
      // Behind the login, so private; pages and content revalidate each time, so a new version shows on reload.
      const asset = new Response(...await env.ASSETS.fetch(request).then((r) => [r.body, r]));
      asset.headers.set("Cache-Control", url.pathname.endsWith(".mp3") ? "private, max-age=604800" : "private, no-cache");
      return asset;
    } catch (e) {
      if (e instanceof HttpError) return json({ error: e.message }, e.status);
      console.error("internal error", e?.message); // no request data, nothing personal
      return json({ error: "internal" }, 500);
    }
  };
}

export default { fetch: createHandler() };
