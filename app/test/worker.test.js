import assert from "node:assert/strict";
import { beforeEach, describe, test } from "node:test";
import { createHandler } from "../src/worker.js";
import { accessKeys, fakeD1, fakeR2 } from "./fakes.js";

const TEAM = "riwayat.cloudflareaccess.com";
const keys = await accessKeys();
const now = () => Math.floor(Date.now() / 1000);
let env, handle;

beforeEach(() => {
  env = {
    DB: fakeD1(), REC: fakeR2(), ACCESS_AUD: "aud-1", ACCESS_TEAM: TEAM, ADMINS: "admin@example.org",
    ASSETS: { fetch: async (req) => new Response(`asset ${new URL(req.url).pathname}`) },
  };
  handle = createHandler({ getKeys: async () => keys.keys });
});

async function token(email, claims = {}) {
  return keys.sign({ aud: ["aud-1"], email, exp: now() + 3600, iss: `https://${TEAM}`, ...claims });
}

async function call(path, { email = "a@example.org", method = "GET", body, headers = {}, jwt } = {}) {
  const h = new Headers(headers);
  const t = jwt ?? (email ? await token(email) : null);
  if (t) h.set("Cf-Access-Jwt-Assertion", t);
  if (method !== "GET" && !h.has("X-Requested-With")) h.set("X-Requested-With", "riwayat");
  if (body !== undefined && !(body instanceof Uint8Array)) {
    h.set("Content-Type", "application/json");
    body = JSON.stringify(body);
  }
  const res = await handle(new Request(`https://app.example${path}`, { method, headers: h, body }), env);
  const type = res.headers.get("Content-Type") ?? "";
  return { status: res.status, json: type.includes("json") ? await res.json() : null, res };
}

const consent = (email = "a@example.org", extra = {}) => call("/api/consent", {
  email, method: "POST", body: { version: "consent-v2", training: true, publish: false, credit: false, name: "أ", ...extra },
});
const count = (table) => env.DB.raw.prepare(`SELECT COUNT(*) AS n FROM ${table}`).get().n;

describe("the Access login", () => {
  test("no token, a bad signature, another app's token or an expired one: refused", async () => {
    assert.equal((await call("/api/me", { email: null })).status, 401);
    const t = await token("a@example.org");
    assert.equal((await call("/api/me", { jwt: t.slice(0, -4) + "AAAA" })).status, 401);
    assert.equal((await call("/api/me", { jwt: await token("a@example.org", { aud: ["other"] }) })).status, 401);
    assert.equal((await call("/api/me", { jwt: await token("a@example.org", { exp: now() - 10 }) })).status, 401);
    assert.equal((await call("/api/me", { jwt: await token("a@example.org", { iss: "https://evil" }) })).status, 401);
  });

  test("a local run may name a person without a token (DEV_EMAIL, never deployed)", async () => {
    env.DEV_EMAIL = "dev@example.org";
    assert.equal((await call("/api/me", { email: null })).status, 401); // app.example: not a local address
    const local = await handle(new Request("http://192.168.1.20:8787/api/me"), env);
    assert.equal((await local.json()).email, "dev@example.org");
  });

  test("the app's own files are served behind the same login", async () => {
    assert.equal((await call("/index.html", { email: null })).status, 401);
    const r = await call("/index.html");
    assert.equal(await r.res.text(), "asset /index.html");
  });

  test("the phone checks for a new version of the app's pages and content each time; audio may stay cached", async () => {
    for (const path of ["/", "/app.js", "/content/scripts.json"]) {
      assert.equal((await call(path)).res.headers.get("Cache-Control"), "private, no-cache", path);
    }
    assert.equal((await call("/content/audio/x.mp3")).res.headers.get("Cache-Control"), "private, max-age=604800");
  });
});

describe("the riwayah a person works on", () => {
  test("Warsh by default; the person may choose Qalun, or both; anything else is refused", async () => {
    await consent();
    assert.deepEqual((await call("/api/me")).json.riwayat, ["warsh"]);
    const set = (riwayat) => call("/api/riwayat", { method: "POST", body: { riwayat } });
    assert.equal((await set(["qaloon"])).status, 200);
    assert.deepEqual((await call("/api/me")).json.riwayat, ["qaloon"]);
    assert.equal((await set(["warsh", "qaloon"])).status, 200);
    assert.deepEqual((await call("/api/me")).json.riwayat, ["warsh", "qaloon"]);
    for (const bad of [[], ["hafs"], "warsh", ["warsh", "warsh"]]) assert.equal((await set(bad)).status, 400, JSON.stringify(bad));
  });

  test("choosing needs consent first; the admin sees each person's riwayat", async () => {
    assert.equal((await call("/api/riwayat", { method: "POST", body: { riwayat: ["qaloon"] } })).status, 403);
    await consent();
    await call("/api/riwayat", { method: "POST", body: { riwayat: ["qaloon"] } });
    const p = (await call("/api/admin/progress", { email: "admin@example.org" })).json.people;
    assert.equal(p[0].riwayat, "qaloon");
  });
});

describe("consent", () => {
  test("before consent, nothing is stored about the person", async () => {
    const r = await call("/api/me");
    assert.deepEqual(r.json, { email: "a@example.org", admin: false, consent: null, consentVersion: "consent-v2" });
    assert.equal(count("people"), 0);
  });

  test("answers are refused before consent", async () => {
    const r = await call("/api/answers", { method: "POST", body: { items: [] } });
    assert.equal(r.status, 403);
  });

  test("accepting stores the person and their choices", async () => {
    assert.equal((await consent()).status, 200);
    const me = (await call("/api/me")).json;
    assert.equal(me.consent.version, "consent-v2");
    assert.equal(me.consent.training, true);
    assert.equal(me.consent.publish, false);
    assert.equal(me.name, "أ");
  });

  test("an unknown consent version is refused", async () => {
    assert.equal((await consent("a@example.org", { version: "consent-v0" })).status, 400);
  });

  test("a POST without the app's header is refused (another site can't post in the person's name)", async () => {
    const r = await call("/api/consent", { method: "POST", body: {}, headers: { "X-Requested-With": "" } });
    assert.equal(r.status, 403);
  });
});

const answer = (id, item, value, extra = {}) => ({
  client_id: id, job: "check", item, value, note: "", content_version: "v1", ...extra,
});

describe("answers", () => {
  beforeEach(async () => { await consent(); });

  test("a resent answer is stored once; a changed answer is kept as history and the latest counts", async () => {
    const post = (items) => call("/api/answers", { method: "POST", body: { items } });
    assert.equal((await post([answer("c1", "1:1:1", "ok"), answer("c2", "1:1:2", "ok")])).status, 200);
    assert.equal((await post([answer("c1", "1:1:1", "ok")])).status, 200);
    assert.equal(count("answers"), 2);
    await post([answer("c3", "1:1:1", "wrong", { note: "بالمد" })]);
    assert.equal(count("answers"), 3);
    const mine = (await call("/api/answers/mine")).json.answers;
    const first = mine.find((a) => a.item === "1:1:1");
    assert.equal(first.value, "wrong");
    assert.equal(first.note, "بالمد");
    assert.equal(mine.length, 2);
  });

  test("an unknown job or an oversized note is refused, and nothing of the batch is stored", async () => {
    const r1 = await call("/api/answers", { method: "POST", body: { items: [answer("c1", "x", "ok", { job: "hack" })] } });
    assert.equal(r1.status, 400);
    const r2 = await call("/api/answers", {
      method: "POST", body: { items: [answer("c2", "1:1:1", "ok"), answer("c3", "1:1:2", "ok", { note: "x".repeat(5001) })] },
    });
    assert.equal(r2.status, 400);
    assert.equal(count("answers"), 0);
  });

  test("structured values (the riwayat chosen for a form) are kept as they were sent", async () => {
    await call("/api/answers", {
      method: "POST", body: { items: [answer("c1", "7/0", { riwayat: ["hafs"], other: "" }, { job: "riwayat" })] },
    });
    const mine = (await call("/api/answers/mine")).json.answers;
    assert.deepEqual(mine[0].value, { riwayat: ["hafs"], other: "" });
  });
});

const audio = new Uint8Array([26, 69, 223, 163, 1, 2, 3, 4]);
const upload = (email = "a@example.org", q = "kind=test&item=1:1-7/correct&client_id=r1&duration=12.5&content_version=v1", type = "audio/webm") =>
  call(`/api/recordings?${q}`, { email, method: "POST", body: audio, headers: { "Content-Type": type } });

describe("recordings", () => {
  test("refused without the consent to use recordings for training and testing", async () => {
    await consent("a@example.org", { training: false });
    assert.equal((await upload()).status, 403);
  });

  test("stored in R2 under the person; only they and the admin can play it", async () => {
    await consent();
    const r = await upload();
    assert.equal(r.status, 200);
    assert.equal(env.REC.objects.size, 1);
    const [key] = env.REC.objects.keys();
    assert.match(key, /^rec\/\d+\/[0-9a-f-]+\.webm$/);
    const own = await call(`/api/recordings/${r.json.id}`);
    assert.deepEqual(new Uint8Array(await own.res.arrayBuffer()), audio);
    await consent("b@example.org");
    assert.equal((await call(`/api/recordings/${r.json.id}`, { email: "b@example.org" })).status, 404);
    await consent("admin@example.org");
    assert.equal((await call(`/api/recordings/${r.json.id}`, { email: "admin@example.org" })).status, 200);
  });

  test("a resent recording is stored once", async () => {
    await consent();
    const a = await upload(), b = await upload();
    assert.equal(a.json.id, b.json.id);
    assert.equal(env.REC.objects.size, 1);
  });

  test("a new take of the same passage replaces the previous one (file and row)", async () => {
    await consent();
    const first = await upload();
    const second = await upload(undefined, "kind=test&item=1:1-7/correct&client_id=r2&content_version=v1");
    assert.notEqual(first.json.id, second.json.id);
    assert.equal(env.REC.objects.size, 1);
    assert.equal(count("recordings"), 1);
    assert.equal((await call(`/api/recordings/${first.json.id}`)).status, 404);
    await upload(undefined, "kind=test&item=2:1-5/correct&client_id=r3&content_version=v1"); // another passage: kept
    assert.equal(count("recordings"), 2);
  });

  test("taqlil takes: an ayah's two readings (with taqlil, plain fath) are kept apart, each replaced by its new take", async () => {
    await consent();
    const take = (item, id) => upload(undefined, `kind=taqlil&item=${item}&client_id=${id}&content_version=v1`);
    assert.equal((await take("20:4/taqlil", "t1")).status, 200);
    assert.equal((await take("20:4/fath", "t2")).status, 200);
    assert.equal(count("recordings"), 2);
    await take("20:4/taqlil", "t3");
    assert.equal(count("recordings"), 2);
    const post = await call("/api/answers", { method: "POST", body: { items: [answer("a1", "20:4/taqlil", { recording: 1 }, { job: "taqlil" })] } });
    assert.equal(post.status, 200);
  });

  test("a new voice note on a word replaces the old one, and the answer no longer points to it", async () => {
    await consent();
    const v1 = await upload(undefined, "kind=voice&item=1:1:1&client_id=v1&content_version=v1");
    await call("/api/answers", { method: "POST", body: { items: [answer("c1", "1:1:1", "wrong", { voice_id: v1.json.id })] } });
    await upload(undefined, "kind=voice&item=1:1:1&client_id=v2&content_version=v1");
    assert.equal(env.REC.objects.size, 1);
    assert.equal(env.DB.raw.prepare("SELECT voice_id FROM answers").get().voice_id, null);
  });

  test("past the ceiling per person, new recordings are refused (replacing a take still works)", async () => {
    env.MAX_BYTES_PER_PERSON = "10";
    await consent();
    assert.equal((await upload()).status, 200); // 8 bytes
    const other = await upload(undefined, "kind=test&item=2:1-5/correct&client_id=r9&content_version=v1");
    assert.equal(other.status, 507);
    assert.equal(other.json.error, "quota");
    const again = await upload(undefined, "kind=test&item=1:1-7/correct&client_id=r10&content_version=v1");
    assert.equal(again.status, 200);
  });

  test("a person deletes one of their recordings: file and row gone, answers no longer point to it", async () => {
    await consent();
    const r = await upload();
    await call("/api/answers", { method: "POST", body: { items: [answer("c1", "1:1:1", "wrong", { voice_id: r.json.id })] } });
    await upload(undefined, "kind=test&item=2:1-5/correct&client_id=r3&content_version=v1"); // another: kept
    await consent("b@example.org");
    assert.equal((await call(`/api/recordings/${r.json.id}`, { email: "b@example.org", method: "DELETE" })).status, 404);
    assert.equal((await call(`/api/recordings/${r.json.id}`, { method: "DELETE" })).status, 200);
    assert.equal(env.REC.objects.size, 1);
    assert.equal(count("recordings"), 1);
    assert.equal(env.DB.raw.prepare("SELECT voice_id FROM answers").get().voice_id, null);
    assert.equal((await call(`/api/recordings/${r.json.id}`, { method: "DELETE" })).status, 404);
  });

  test("not audio, an unknown kind or too large: refused", async () => {
    await consent();
    assert.equal((await upload(undefined, undefined, "text/html")).status, 415);
    assert.equal((await upload(undefined, "kind=other&item=x&client_id=r2&content_version=v1")).status, 400);
    const big = new Uint8Array(21 * 1024 * 1024);
    const r = await call("/api/recordings?kind=test&item=x&client_id=r3&content_version=v1",
      { method: "POST", body: big, headers: { "Content-Type": "audio/mp4" } });
    assert.equal(r.status, 413);
    assert.equal(env.REC.objects.size, 0);
  });
});

describe("withdrawing", () => {
  beforeEach(async () => {
    await consent();
    await call("/api/answers", { method: "POST", body: { items: [answer("c1", "1:1:1", "ok")] } });
    await upload();
  });

  test("the recordings only: deleted from R2 and the table, the answers stay", async () => {
    assert.equal((await call("/api/withdraw", { method: "POST", body: { what: "recordings" } })).status, 200);
    assert.equal(env.REC.objects.size, 0);
    assert.equal(count("recordings"), 0);
    assert.equal(count("answers"), 1);
  });

  test("everything: nothing left about the person, and the consent screen comes back", async () => {
    await call("/api/withdraw", { method: "POST", body: { what: "all" } });
    for (const t of ["people", "consents", "answers", "recordings"]) assert.equal(count(t), 0, t);
    assert.equal(env.REC.objects.size, 0);
    assert.equal((await call("/api/me")).json.consent, null);
  });
});

describe("admin", () => {
  test("only the admins listed in the settings", async () => {
    await consent();
    assert.equal((await call("/api/admin/progress")).status, 403);
    assert.equal((await call("/api/admin/export")).status, 403);
  });

  test("progress per person, the export, and deleting a person's data for them", async () => {
    await consent();
    await call("/api/answers", { method: "POST", body: { items: [answer("c1", "1:1:1", "ok"), answer("c2", "q", "x", { job: "question" })] } });
    await upload();
    const admin = { email: "admin@example.org" };
    const p = (await call("/api/admin/progress", admin)).json.people;
    assert.equal(p.length, 1);
    assert.equal(p[0].email, "a@example.org");
    assert.deepEqual(p[0].answers, { check: 1, question: 1 });
    assert.equal(p[0].recordings, 1);
    const ex = (await call("/api/admin/export", admin)).json;
    assert.equal(ex.answers.length, 2);
    assert.equal(ex.recordings.length, 1);
    assert.equal(ex.people[0].consent.version, "consent-v2");
    const r = await call("/api/admin/delete", { ...admin, method: "POST", body: { person: p[0].id, what: "all" } });
    assert.equal(r.status, 200);
    assert.equal(count("people"), 0);
    assert.equal(env.REC.objects.size, 0);
  });
});
