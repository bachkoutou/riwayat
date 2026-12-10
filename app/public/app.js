// The correction app (spec: docs/specs/2026-12-03-correction-app.md). No framework, no build step, no third party.
const $ = (sel, el = document) => el.querySelector(sel);
const view = $("#view");
const AR = (n) => String(n).replace(/\d/g, (d) => "٠١٢٣٤٥٦٧٨٩"[d]);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const uid = () => crypto.randomUUID();
const RIWAYAT = { hafs: "حفص", warsh: "ورش", qaloon: "قالون" };
const VERDICT = { ok: "صحيح", wrong: "خطأ", also: "وجه آخر" };
// The riwayah the person is working on (docs/specs/2026-12-03-qalun-in-the-app.md). Warsh items keep their ids;
// the same word or passage in Qalun is "qaloon/<id>", so the answers never mix. The differences table and the
// questions (ids of their own) are not prefixed.
let riw = "warsh";
const SCOPED = new Set(["check", "record", "voice", "test", "taqlil"]);
const key = (job, item) => (riw !== "warsh" && SCOPED.has(job) ? `${riw}/${item}` : item);

// ------------------------------------------------------------------------------------------- server and content

async function api(path, opts = {}) {
  const headers = { "X-Requested-With": "riwayat", ...(opts.headers || {}) };
  let body = opts.body;
  if (body && !(body instanceof Blob)) { headers["Content-Type"] = "application/json"; body = JSON.stringify(body); }
  const res = await fetch(path, { method: opts.method || "GET", headers, body, credentials: "same-origin" });
  if (res.status === 401) { location.reload(); throw new Error("login"); }
  if (!res.ok) {
    const e = new Error((await res.json().catch(() => ({}))).error || res.status);
    e.status = res.status;
    throw e;
  }
  return res.headers.get("Content-Type")?.includes("json") ? res.json() : res;
}

const content = {};
async function load(name) {
  const k = `${riw}/${name}`;
  if (!(k in content)) {
    const res = await fetch(`/content/${k}.json`);
    content[k] = res.ok ? await res.json() : null; // not made yet for this riwayah (Qalun, while its rules are drafted)
  }
  return content[k];
}
const contentVersion = () => content[`${riw}/ayahs`]?.version || content[`${riw}/questions`]?.version || "";

// ---------------------------------------------------------------- answers: saved on the phone first, then sent

const QKEY = "riwayat-queue-v1", MKEY = "riwayat-mine-v1";
const queue = JSON.parse(localStorage.getItem(QKEY) || "[]");
let mine = JSON.parse(localStorage.getItem(MKEY) || "{}"); // "job|item" -> latest answer
const keep = () => { localStorage.setItem(QKEY, JSON.stringify(queue)); localStorage.setItem(MKEY, JSON.stringify(mine)); netState(); };

function answer(job, item, value, note = "", extra = {}) {
  const a = { client_id: uid(), job, item: key(job, item), value, note, content_version: contentVersion(), ...extra };
  mine[`${job}|${a.item}`] = a;
  queue.push(a);
  keep();
  flush();
  return a;
}
const latest = (job, item) => mine[`${job}|${key(job, item)}`];

let flushing = false;
async function flush() {
  if (flushing || !queue.length || !navigator.onLine) return;
  flushing = true;
  try {
    while (queue.length) {
      const batch = queue.slice(0, 50);
      await api("/api/answers", { method: "POST", body: { items: batch } });
      queue.splice(0, batch.length);
      keep();
    }
  } catch (e) {
    // A batch the server refuses as malformed would block the queue for ever: drop it and say so. Anything else
    // (no network, the server down) stays queued and is retried.
    if (e.status === 400) { queue.splice(0, 50); keep(); toast("رُفضت بعض الإجابات: أخبروا صاحب المشروع"); }
  } finally { flushing = false; netState(); }
}
function netState() {
  $("#net").textContent = !navigator.onLine ? "غير متصل: الإجابات محفوظة على الجهاز"
    : queue.length ? `${AR(queue.length)} إجابة لم تُرسل بعد` : "";
}
addEventListener("online", flush);
addEventListener("offline", netState);
setInterval(flush, 30000);

async function syncMine() {
  try {
    const { answers } = await api("/api/answers/mine");
    // Online, the server is the reference (answers deleted there, on request, disappear here too); only the
    // answers not sent yet are added from the phone.
    mine = {};
    for (const a of answers) mine[`${a.job}|${a.item}`] = a;
    for (const a of queue) mine[`${a.job}|${a.item}`] = a;
    keep();
  } catch { /* offline: keep what the phone has */ }
}

function toast(text) {
  const t = document.createElement("div");
  t.className = "toast"; t.textContent = text;
  document.body.append(t);
  setTimeout(() => t.remove(), 2500);
}

// ------------------------------------------------------------------------------------------------- recording

const MIME = ["audio/webm;codecs=opus", "audio/mp4", "audio/webm", "audio/ogg;codecs=opus"];
const MAX_SECONDS = 600;

// A recorder bound to an element: record, stop, listen, then hand the blob to onDone.
function recorder(el, onDone) {
  let rec, chunks, started, timer, stream;
  const paint = (state, blob) => {
    if (state === "idle") el.innerHTML = `<div class="rec"><button class="primary" data-a="start">● ابدأ التسجيل</button></div>`;
    if (state === "rec") el.innerHTML = `<div class="rec"><span class="dot"></span><span class="time">٠:٠٠</span><button data-a="stop">■ إيقاف</button></div>`;
    if (state === "done") {
      el.innerHTML = `<div class="rec"><audio controls src="${URL.createObjectURL(blob)}"></audio>
        <button class="primary" data-a="send">إرسال</button><button data-a="redo">إعادة</button></div>`;
    }
  };
  const start = async () => {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: true } });
    } catch { toast("لم يُسمح باستعمال الميكروفون"); return; }
    const type = MIME.find((m) => window.MediaRecorder?.isTypeSupported?.(m)) || "";
    rec = new MediaRecorder(stream, type ? { mimeType: type } : {});
    chunks = [];
    rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    rec.onstop = () => {
      clearInterval(timer);
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(chunks, { type: (rec.mimeType || "audio/webm").split(";")[0] });
      el.blob = blob; el.duration = (Date.now() - started) / 1000;
      paint("done", blob);
    };
    rec.start(1000);
    started = Date.now();
    paint("rec");
    timer = setInterval(() => {
      const s = Math.floor((Date.now() - started) / 1000);
      const t = $(".time", el);
      if (t) t.textContent = `${AR(Math.floor(s / 60))}:${AR(String(s % 60).padStart(2, "0"))}`;
      if (s >= MAX_SECONDS) rec.stop();
    }, 500);
  };
  el.onclick = async (e) => {
    const a = e.target.dataset.a;
    if (a === "start") start();
    if (a === "stop") rec.stop();
    if (a === "redo") paint("idle");
    if (a === "send") {
      e.target.disabled = true;
      try { await onDone(el.blob, el.duration); } catch (err) {
        toast(err.status === 507 ? "بلغتم الحد الأقصى لحجم التسجيلات: تواصلوا مع صاحب المشروع" : "تعذّر الإرسال: حاولوا مرة أخرى");
        e.target.disabled = false;
      }
    }
  };
  paint("idle");
}

async function uploadRecording(blob, duration, kind, item, clientId) {
  const q = new URLSearchParams({ kind, item: key(kind, item), client_id: clientId, duration: duration.toFixed(1), content_version: contentVersion() });
  const res = await api(`/api/recordings?${q}`, { method: "POST", body: blob, headers: { "Content-Type": blob.type || "audio/webm" } });
  return res.id;
}

// ------------------------------------------------------------------------------------------------------ views

// How to read the app: shown on the home page (open on the first visits) and linked from each job.
const GUIDE = () => `
<details class="card guide" id="guide">
  <summary><b>طريقة المراجعة: اقرؤوا هذا أولًا</b></summary>
  <ul>
    <li><b>النطق المكتوب بالأخضر</b> هو نطق الكلمة كما تُقرأ <b>موصولةً داخل الآية</b>: من أول الآية إلى آخرها، بلا وقف ولا
      ابتداء في وسطها، ولو عند علامات الوقف الصغيرة (ۖ ۚ): فـ«وَبَرْقٌ يَجْعَلُونَ» تُكتب «وَّبَرْقُ يَّجْعَلُونَ». فاحكموا على الكلمة في هذا السياق، لا كما تُقرأ منفردة.</li>
    <li>لذلك: <b>أول كلمة في الآية</b> تُكتب كما يُبتدأ بها (مثل «ءَرَّحْمَانِ» بالهمزة)، و<b>ما بعدها</b> يُكتب موصولًا
      (فلا تظهر همزة الوصل، ولا لام التعريف قبل الحرف الشمسي، مثل «رَّحِيمْ»)، و<b>آخر كلمة</b> تُكتب موقوفًا عليها
      (ساكنة الآخر).</li>
    <li>الابتداء بكلمة من وسط الآية، والوصل بين آيتين، لا يعرفهما البرنامج بعد: لا تحكموا عليهما هنا.</li>
    <li><b>العلامات في السطر الأخضر:</b> ّ شدّة · ٓ مدّ أطول من حركتين (ويُذكر تحت الكلمة نوعه ومقداره) · ۪ تحت الحرف
      إمالة أو تقليل · ٴ همزة مسهّلة · ں نون مخفاة.</li>
    <li><b>مقادير المدود</b> المكتوبة مسودةٌ على ${riw === "warsh" ? "طريق الأزرق" : "طريق أبي نشيط"}: إن كان المقدار عندكم غير ذلك، أو تقبلون مقادير أخرى، فاختاروا
      «وجه آخر» واكتبوا ذلك.</li>
    <li><b>كل كلمة صحيحة ما لم تعلّموها.</b> اضغطوا على الكلمة: <b>خطأ</b> (واكتبوا الصواب، أو سجّلوه بأصواتكم)، أو
      <b>وجه آخر</b> (النطق صحيح، ويُقرأ أيضًا بوجه آخر تذكرونه). ثم «الآية صحيحة إلا ما علّمته» للانتقال إلى الآية التالية.</li>
    <li><b>العلامات الملوّنة تحت الكلمات</b> (خف، دغ، نق، مد…) تدل على القواعد التي طبّقها البرنامج، وشرحها في أسفل الصفحة.
      فإن كان النطق صحيحًا فلا حاجة إلى تعليمه.</li>
    <li><b>عند التلاوة والتسجيل:</b> يُستحب أن تكونوا على وضوء، مستقبلين القبلة إن تيسّر، في مكان هادئ، والهاتف على بُعد شبر
      تقريبًا. اقرؤوا بقراءتكم المعتادة على رواية ${RIWAYAT[riw]}، بلا تكلّف.</li>
    <li>البرنامج مسودة، وأنتم المرجع: كل ملاحظة تصحّح قاعدة.</li>
  </ul>
</details>`;
const guideLink = `<p class="muted"><a href="#/" onclick="localStorage.setItem('riwayat-guide-open','1')">طريقة المراجعة</a></p>`;

let me;

async function home() {
  const [ayahs, diffs, scripts, questions, taqlil] = await Promise.all(["ayahs", "differences", "scripts", "questions", "taqlil"].map(load));
  const n = (job, ids) => ids.filter((id) => latest(job, id)).length;
  const soon = `قريبًا: نُعِدّ نطق ${RIWAYAT[riw]}`;
  const jobs = [
    !ayahs ? [null, "١. مراجعة الكلمات", soon, ""] : ["#/check", "١. مراجعة الكلمات", "استمعوا للآية، وانظروا كيف ينطق البرنامج كل كلمة، وعلّموا ما فيه خطأ.",
      `${AR(ayahs.sections.flatMap((s) => s.ayahs).filter((a) => ["done", "flagged"].includes(ayahState(a))).length)} من ${AR(ayahs.sections.flatMap((s) => s.ayahs).length)} آية`],
    ["#/riwayat/" + (1 + Math.floor(Math.max(0, diffs.items.findIndex((d) => !latest("riwayat", String(d.id)))) / PER_PAGE)), "٢. نسبة الأوجه إلى الروايات", "لكل كلمة تختلف فيها الروايات: من يقرأ بكل وجه؟",
      `${AR(n("riwayat", diffs.items.map((d) => String(d.id))))} من ${AR(diffs.items.length)}`],
    !scripts ? [null, "٣. تسجيل تلاوات الاختبار", soon, ""] : ["#/record", "٣. تسجيل تلاوات الاختبار", "اقرؤوا مقاطع قصيرة: صحيحة، ومع كلمات مغيّرة عمدًا.",
      `${AR(scripts.items.filter((s) => recorded(s.id)).length)} من ${AR(scripts.items.length)}`],
    ["#/questions", "٤. أسئلة", "قرارات لا يتخذها إلا أهل الرواية.",
      `${AR(n("question", questions.items.map((q) => q.id)))} من ${AR(questions.items.length)}`],
    ...(taqlil ? [["#/taqlil", "٥. تسجيل كلمات التقليل", "آيات قصيرة، تُقرأ مرتين: بالتقليل، ثم بالفتح الخالص.",
      `${AR(taqlil.items.filter((t) => taqlilDone(t.id)).length)} من ${AR(taqlil.items.length)}`]] : []),
  ];
  view.innerHTML = `<h1>السلام عليكم${me.name ? " " + esc(me.name) : ""}</h1>
    ${riwayahChoice()}
    ${installBox(true)}
    ${GUIDE()}
    <div class="jobs">${jobs.map(([href, t, d, c]) => href === null ? `<div class="card muted"><b>${t}</b><br>${d}</div>` : `<a class="card" href="${href}"><span class="count">${c}</span><b>${t}</b><br><span class="muted">${d}</span></a>`).join("")}</div>
    <div class="menu">
      <a href="#/about">حول التطبيق</a>
      ${me.admin ? `<a href="#/admin">صفحة الإدارة</a>` : ""}
    </div>
    <h2>بياناتكم</h2>
    <p class="muted">التسجيل: ${me.consent.training ? "موافق" : "غير موافق"} · النشر: ${me.consent.publish ? "موافق" : "غير موافق"} ·
      ذكر الاسم: ${me.consent.credit ? "موافق" : "غير موافق"}</p>
    <div class="menu"><a href="#/consent">تغيير اختياراتي</a></div>
    <p><button class="danger" data-w="recordings">حذف تسجيلاتي</button><button class="danger" data-w="all">حذف كل ما يخصّني</button></p>
    <p class="muted" id="wmsg"></p>`;
  if (Object.keys(mine).length < 20 || localStorage.getItem("riwayat-guide-open") === "1") $("#guide").open = true;
  localStorage.removeItem("riwayat-guide-open");
  view.querySelectorAll("[data-riw]").forEach((b) => b.onclick = () => { setRiwayah(b.dataset.riw); home(); });
  wireInstall(home);
  $("#riwset")?.addEventListener("click", riwayahSettings);
  view.querySelectorAll("[data-w]").forEach((b) => b.onclick = async () => {
    if (!b.dataset.sure) { b.dataset.sure = "1"; b.textContent += ": اضغطوا مرة أخرى للتأكيد"; return; }
    await api("/api/withdraw", { method: "POST", body: { what: b.dataset.w } });
    if (b.dataset.w === "all") { localStorage.clear(); location.hash = "#/"; location.reload(); }
    else $("#wmsg").textContent = "حُذفت تسجيلاتكم.";
  });
}

// Which riwayah: a switch when the person works on both, and a link to change what they work on.
function riwayahChoice() {
  const both = me.riwayat.length > 1;
  return `<div class="riw">${both ? me.riwayat.map((r) => `<button data-riw="${r}" class="${r === riw ? "primary" : ""}">${RIWAYAT[r]}</button>`).join("")
    : `<span>تراجعون رواية <b>${RIWAYAT[riw]}</b></span>`} <button type="button" id="riwset" class="small-btn">تغيير</button></div>`;
}
function setRiwayah(r) {
  riw = r;
  document.body.dataset.riw = r; // the mushaf text in this riwayah's KFGQPC font (style.css)
  localStorage.setItem("riwayat-current", r);
  document.title = $("#top .home span").textContent = `مراجعة رواية ${RIWAYAT[r]}`;
}
function riwayahSettings() {
  view.innerHTML = `<h1>الرواية التي تراجعونها</h1>
    <p>${["warsh", "qaloon"].map((r) => `<label class="check"><input type="checkbox" value="${r}" ${me.riwayat.includes(r) ? "checked" : ""}> ${RIWAYAT[r]}</label>`).join("")}</p>
    <p class="muted">إن اخترتم الروايتين ظهر في الصفحة الرئيسية زرّ للتنقّل بينهما، وتُحفظ إجابات كل رواية وحدها.</p>
    <button class="primary" id="rsave">حفظ</button>`;
  $("#rsave").onclick = async () => {
    const chosen = [...view.querySelectorAll("input:checked")].map((c) => c.value);
    if (!chosen.length) { toast("اختاروا رواية واحدة على الأقل"); return; }
    await api("/api/riwayat", { method: "POST", body: { riwayat: chosen } });
    me.riwayat = chosen;
    setRiwayah(chosen.includes(riw) ? riw : chosen[0]);
    location.hash = "#/"; home();
  };
}

async function consentView() {
  const html = await (await fetch(`/${me.consentVersion}.html`)).text();
  view.innerHTML = `<form id="cf">${html}<p><button class="primary" type="submit">أوافق وأبدأ</button></p></form>`;
  const f = $("#cf");
  if (me.consent) for (const k of ["training", "publish", "credit"]) f[k].checked = me.consent[k];
  if (me.name) f.name.value = me.name;
  f.onsubmit = async (e) => {
    e.preventDefault();
    await api("/api/consent", { method: "POST", body: {
      version: me.consentVersion, training: f.training.checked, publish: f.publish.checked, credit: f.credit.checked, name: f.name.value.trim(),
    } });
    me = await api("/api/me");
    me.riwayat ||= ["warsh"];
    setRiwayah(me.riwayat.includes(riw) ? riw : me.riwayat[0]);
    await syncMine();
    // The consent page may already be at "#/" (shown in place of the home page): then no hashchange fires.
    if ((location.hash || "#/") === "#/") route(); else location.hash = "#/";
  };
}

// Signs under each word for the rules the program applied (families of close rules share a sign), with a legend
// at the bottom: the reciters see the rule is known and applied, and needn't flag it.
const SIGNS = [
  { sign: "خف", color: "#d9822b", label: "إخفاء: النون المخفاة (ں)", rules: ["ikhfa"] },
  { sign: "دغ", color: "#5b8a5b", label: "إدغام: الحرف الأول لا يُنطق، ويُشدَّد ما بعده", rules: ["idgham"] },
  { sign: "قل", color: "#2b7bb9", label: "إقلاب: النون ميمًا قبل الباء", rules: ["iqlab"] },
  { sign: "مل", color: "#8a5a44", label: "إمالة أو تقليل (۪)", rules: ["imala"] },
  { sign: "نق", color: "#3f6fd1", label: "نقل حركة الهمزة إلى الساكن قبلها (وفي لام التعريف، وإلى التنوين)", rules: ["naql", "naql-al-short", "naql-onto-tanwin"] },
  { sign: "هز", color: "#c0392b", label: "الهمزتان (في كلمة أو من كلمتين): تسهيل إحداهما أو إسقاطها، والهمزة المسهّلة (ٴ)", rules: ["two-hamzas-across-words", "two-hamzas-in-word", "tasheel"] },
  { sign: "خت", color: "#117a65", label: "اختلاس الكسرة («نِعِمَّا»)", rules: ["ikhtilas"] },
  { sign: "صل", color: "#7d3c98", label: "صلة ميم الجمع قبل الهمز", rules: ["silat-mim"] },
  { sign: "حذ", color: "#7f8c8d", label: "حذف حرف المد في الوصل قبل همزة الوصل", rules: ["madd-shortened-before-wasl"] },
  { sign: "لّ", color: "#16a085", label: "لام مشدّدة: الذي والذين والتي، واسم الجلالة", rules: ["alladhina-lam", "allah-lam", "sun-lam"] },
  { sign: "بدء", color: "#34495e", label: "أول الآية: يُبتدأ بالكلمة (بهمزة الوصل، أو بالهمزة التي تُنقل في الوصل)", rules: ["wasl-start", "naql-at-ayah-start"] },
  { sign: "قف", color: "#555", label: "آخر الآية: الوقف عليها (يسكن آخرها)", rules: ["waqf"] },
  { sign: "حر", color: "#9b59b6", label: "الحروف المقطعة: تُنطق بأسمائها", rules: ["opening-letters"] },
  { sign: "كس", color: "#6c7a89", label: "كسر نون التنوين قبل همزة الوصل", rules: ["tanwin-before-wasl"] },
  { sign: "أنا", color: "#a04000", label: "ألف «أنا»: تُنطق قبل الهمز وعند الوقف فقط", rules: ["ana-alif"] },
];
// Qalun has no naql: the one rule of that family it uses (an alif of al- after a prefix) gets no sign there.
// A sign per kind of madd, with its count (from the content, so it follows the riwayah): one object per kind, so
// the legend lists each kind once.
const MADD_SIGN = { "منفصل": "نفص", "متصل": "متص", "متصل عند الوقف": "متص", "لازم": "لزم", "عارض للسكون": "عرض", "لين": "لين", "بدل": "بدل" };
const maddSigns = {};
const maddSign = (m) => (maddSigns[`${riw}|${m.kind}|${m.counts}`] ||= {
  sign: MADD_SIGN[m.kind] || "مد", color: "#b5651d", label: `مدّ ${m.kind}: ${m.counts}` });
const signsFor = (w) => [
  ...SIGNS.filter((g) => g.rules?.some((r) => w.rules.includes(r) && !(riw === "qaloon" && r === "naql-al-short"))),
  ...new Set((w.madd || []).map(maddSign)),
];
const badge = (g) => `<span class="sg" style="--c:${g.color}">${g.sign}</span>`;

// Job 1, the list: every ayah of the sample with its state, and a button to go on from the first one not done.
const ayahState = (a) => {
  const v = a.words.map((w) => latest("check", w.id)?.value);
  if (v.some((x) => x === "wrong" || x === "also")) return "flagged";
  return v.every(Boolean) ? "done" : v.some(Boolean) ? "part" : "todo";
};
async function checkIndex() {
  const ayahs = await load("ayahs");
  const all = ayahs.sections.flatMap((s) => s.ayahs);
  const done = all.filter((a) => ayahState(a) !== "todo" && ayahState(a) !== "part").length;
  const first = all.find((a) => ["todo", "part"].includes(ayahState(a)));
  view.innerHTML = `<h1>مراجعة الكلمات</h1>
    <p>راجعتم ${AR(done)} من ${AR(all.length)} آية.</p>
    ${first ? `<p><a class="primary-link" href="#/check/${first.id}">تابع من حيث توقفت ← ${esc(ayahs.sections.find((s) => s.surah === first.surah).name)} ${AR(first.ayah)}</a></p>`
      : `<p class="note">أتممتم العيّنة كلها، جزاكم الله خيرًا. يمكنكم الرجوع إلى أي آية لتعديل إجاباتكم.</p>`}
    <p class="muted small"><span class="tile done">✓</span> راجعتموها · <span class="tile flagged">!</span> فيها كلمات علّمتموها ·
      <span class="tile part">…</span> بدأتموها · <span class="tile todo">١</span> لم تُراجع</p>
    ${ayahs.sections.map((s) => {
      const n = s.ayahs.filter((a) => ["done", "flagged"].includes(ayahState(a))).length;
      return `<h2>${esc(s.name)} <span class="muted small">${AR(n)} من ${AR(s.ayahs.length)}</span></h2>
        <div class="tiles">${s.ayahs.map((a) => `<a class="tile ${ayahState(a)}" href="#/check/${a.id}">${AR(a.ayah)}</a>`).join("")}</div>`;
    }).join("")}`;
}

// Job 1: one ayah per screen, its words side by side (the text, and under it how the program says it). Every word
// is correct unless flagged: tap a word to flag it; «الآية صحيحة…» saves the unflagged words as correct.
async function checkView(id) {
  const [ayahs, rules] = await Promise.all([load("ayahs"), load("rules")]);
  const all = ayahs.sections.flatMap((s) => s.ayahs.map((a) => ({ ...a, name: s.name })));
  const i = Math.max(0, all.findIndex((a) => a.id === id));
  const a = all[i], prev = all[i - 1], next = all[i + 1];
  const state = (w) => latest("check", w.id)?.value;
  const reviewed = a.words.every((w) => state(w));
  const chips = a.words.map((w) => `<button class="chip" data-id="${w.id}">
      <span class="t">${esc(w.text)}</span><span class="s">${esc(w.said)}</span><span class="sgs">${signsFor(w).map(badge).join("")}</span></button>`).join("");
  const used = [...new Set(a.words.flatMap(signsFor))];
  view.innerHTML = `<p class="small"><a class="back" href="#/check">قائمة الآيات</a></p>
    <div class="nav"><a class="pill" href="#/check/${prev?.id || a.id}">→ السابقة</a><b>${esc(a.name)} ${AR(a.ayah)}</b><a class="pill" href="#/check/${next?.id || a.id}">التالية ←</a></div>
    <div class="player">${a.audio.length ? a.audio.map((r, k) => `<button data-play="${k}">▶ ${esc(r.name)}</button>`).join("")
      : `<span class="muted small">لا تلاوة مسجّلة لهذه الرواية في التطبيق بعد: اقرؤوا الآية بأنفسكم.</span>`}</div>
    <div class="covers" id="covers"></div>
    <p class="muted small">كل كلمة صحيحة ما لم تعلّموها. اضغطوا على كلمة لتعليمها خطأً أو وجهًا آخر، أو لرؤية قواعدها. ${guideLink.replace(/<\/?p[^>]*>/g, "")}</p>
    <div class="ayah-words">${chips}</div>
    ${reviewed ? `<p class="muted small">✓ راجعتم هذه الآية.</p>` : ""}
    <p><button class="primary wide" id="done">${next ? "الآية صحيحة إلا ما علّمته ← التالية" : "الآية صحيحة إلا ما علّمته ← انتهت العيّنة"}</button></p>
    ${used.length ? `<div class="legend"><b>علامات القواعد في هذه الآية</b> <span class="muted small">(البرنامج يطبّقها: لا حاجة إلى تعليمها إن كانت صحيحة)</span>
      <ul>${used.map((g) => `<li>${badge(g)} ${esc(g.label)}</li>`).join("")}</ul></div>` : ""}
    <div id="sheet" class="sheet" hidden></div>`;

  // The public recordings: a reciter's files are played one after the other.
  let audio = null;
  view.querySelectorAll("[data-play]").forEach((b) => b.onclick = () => {
    const r = a.audio[Number(b.dataset.play)];
    if (audio) audio.pause();
    let k = 0;
    audio = new Audio(`/content/${riw}/${r.files[0]}`);
    audio.onended = () => { if (++k < r.files.length) { audio.src = `/content/${riw}/${r.files[k]}`; audio.play(); } };
    audio.play();
    $("#covers").textContent = r.covers.length > 1 ? `هذا التسجيل يشمل الآيات ${r.covers.map((c) => AR(c.split(":")[1])).join(" و")}` : "";
  });

  const paint = () => view.querySelectorAll(".chip").forEach((c) => {
    const v = latest("check", c.dataset.id)?.value;
    c.classList.toggle("wrong", v === "wrong");
    c.classList.toggle("also", v === "also");
  });
  const sheet = $("#sheet");
  let open = null;
  const openSheet = (w) => {
    open = w.id;
    view.querySelectorAll(".chip").forEach((c) => c.classList.toggle("sel", c.dataset.id === w.id));
    const cur = latest("check", w.id);
    const tags = w.rules.filter((r) => rules.rules[r]).map((r) => `<button class="rule" data-rule="${r}">${esc(rules.rules[r].name_ar)}</button>`).join("");
    sheet.innerHTML = `<div class="sheet-head"><span class="t">${esc(w.text)}</span> <span class="s">${esc(w.said)}</span>
        <button class="close" data-a="close">✕</button></div>
      ${w.madd?.length ? `<div class="madd">${w.madd.map((m) => `«${esc(m.at)}»: مدّ ${esc(m.kind)}، ${esc(m.counts)} (مسودة)`).join(" · ")}</div>` : ""}
      ${tags ? `<div>${tags}</div><div class="rule-box"></div>` : ""}
      ${me.admin ? `<div class="code">${esc(w.code)}</div>` : ""}
      <div class="verdict"><button data-v="wrong" class="${cur?.value === "wrong" ? "on" : ""}">خطأ</button><button data-v="also" class="${cur?.value === "also" ? "on" : ""}">وجه آخر</button>
        ${cur && cur.value !== "ok" ? `<button data-v="ok">إلغاء: صحيحة</button>` : ""}</div>
      <textarea placeholder="ما الصواب؟ أو ما الوجه الآخر؟">${esc(cur?.value !== "ok" ? cur?.note || "" : "")}</textarea>
      <div class="voice"></div>`;
    sheet.hidden = false;
    const note = $("textarea", sheet);
    const extra = () => { const p = latest("check", w.id); return p?.voice_id ? { voice_id: p.voice_id } : {}; };
    sheet.querySelectorAll("[data-v]").forEach((b) => b.onclick = () => {
      answer("check", w.id, b.dataset.v, b.dataset.v === "ok" ? "" : note.value, b.dataset.v === "ok" ? {} : extra());
      paint();
      if (b.dataset.v === "ok") closeSheet(); else openSheet(w);
    });
    let t;
    note.oninput = () => {
      clearTimeout(t);
      t = setTimeout(() => {
        const p = latest("check", w.id);
        answer("check", w.id, p && p.value !== "ok" ? p.value : "wrong", note.value, extra());
        paint();
      }, 800);
    };
    sheet.querySelectorAll("[data-rule]").forEach((b) => b.onclick = () => {
      const r = rules.rules[b.dataset.rule], box = $(".rule-box", sheet);
      const same = box.dataset.open === b.dataset.rule;
      box.innerHTML = same ? "" : `<div class="rule-text"><b>${esc(r.name_ar)}</b>: ${esc(r.what_ar)} <span class="muted">(${r.status === "confirmed" ? "مؤكَّدة" : "مسودة"})</span></div>`;
      box.dataset.open = same ? "" : b.dataset.rule;
    });
    $("[data-a=close]", sheet).onclick = closeSheet;
    if (me.consent.training) {
      recorder($(".voice", sheet), async (blob, dur) => {
        const vid = await uploadRecording(blob, dur, "voice", w.id, uid());
        const p = latest("check", w.id);
        answer("check", w.id, p && p.value !== "ok" ? p.value : "also", note.value, { voice_id: vid });
        paint();
        $(".voice", sheet).innerHTML = `<p class="muted">أُرسل التسجيل.</p>`;
      });
      $(".voice", sheet).insertAdjacentHTML("afterbegin", `<p class="muted small">أو سجّلوا النطق الصحيح بأصواتكم:</p>`);
    }
  };
  const closeSheet = () => { sheet.hidden = true; open = null; view.querySelectorAll(".chip").forEach((c) => c.classList.remove("sel")); };
  view.querySelectorAll(".chip").forEach((c) => c.onclick = () => {
    const w = a.words.find((x) => x.id === c.dataset.id);
    if (open === w.id) closeSheet(); else openSheet(w);
  });
  $("#done").onclick = () => {
    for (const w of a.words) if (!latest("check", w.id)) answer("check", w.id, "ok");
    location.hash = next ? `#/check/${next.id}` : "#/check";
  };
  paint();
}

// Job 2: a table of differences, a page at a time; each form a row, a cell per riwayah, filled in from the mushafs.
const PER_PAGE = 12;
async function riwayatView(n) {
  const items = (await load("differences")).items;
  const pages = Math.ceil(items.length / PER_PAGE);
  const p = Math.min(pages, Math.max(1, Number(n) || 1));
  const page = items.slice((p - 1) * PER_PAGE, p * PER_PAGE);
  const R = Object.keys(RIWAYAT);
  const rows = page.map((d) => {
    const cur = latest("riwayat", String(d.id))?.value;
    return d.forms.map((f, k) => {
      const chosen = cur?.forms?.[k]?.riwayat || f.from;
      return `<tr class="${k === 0 ? "first" : ""}" data-d="${d.id}" data-k="${k}">
        <td class="w">${k === 0 ? `<span class="pos">${esc(d.warsh)}${cur ? " ✓" : ""}</span>` : ""}
          <span class="t${f.texts.warsh ? " kf-warsh" : f.texts.hafs ? "" : " kf-qaloon"}">${esc(f.texts.warsh || f.texts.hafs || f.texts.qaloon)}</span><span class="s">${esc(f.said)}</span></td>
        ${R.map((r) => `<td class="cell${chosen.includes(r) ? " on" : ""}" data-r="${r}">${chosen.includes(r) ? "✓" : ""}</td>`).join("")}</tr>`;
    }).join("");
  }).join("");
  view.innerHTML = `<div class="nav"><a class="pill" href="#/riwayat/${Math.max(1, p - 1)}">→ السابق</a><b>صفحة ${AR(p)} من ${AR(pages)}</b><a class="pill" href="#/riwayat/${Math.min(pages, p + 1)}">التالي ←</a></div>
    <p class="small muted">الخانات معبّأة من المصاحف. اضغطوا الخانة لإضافة رواية أو حذفها، ثم احفظوا الصفحة كلها.</p>
    <table class="rtable"><thead><tr><th>الكلمة</th>${R.map((r) => `<th>${RIWAYAT[r]}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table>
    <button class="primary wide" id="save">حفظ هذه الصفحة${p < pages ? " والانتقال إلى التالية" : ""}</button>`;
  view.querySelectorAll("td.cell").forEach((td) => td.onclick = () => {
    td.classList.toggle("on"); td.textContent = td.classList.contains("on") ? "✓" : "";
  });
  $("#save").onclick = () => {
    for (const d of page) {
      const forms = d.forms.map((f, k) => ({ code: f.code, other: "",
        riwayat: [...view.querySelectorAll(`tr[data-d="${d.id}"][data-k="${k}"] td.cell.on`)].map((td) => td.dataset.r) }));
      answer("riwayat", String(d.id), { forms });
    }
    location.hash = p < pages ? `#/riwayat/${p + 1}` : "#/";
  };
}

// Job 3: the list of scripts, then one script.
const KIND = { correct: "قراءة صحيحة", riwayah: "مع كلمات مغيّرة عمدًا" };
// «من الٓمٓ ﴿١﴾ إلى أُولَٰٓئِكَ عَلَيٰ هُدٗي ﴿٥﴾»: where a passage starts and ends, by the first words of its first and last ayah.
// Settings, kept on this phone: the mushaf font (the usual eastern letters, or the King Fahd Complex's font of the
// riwayah, with the Maghribi fa and qaf) and the size of the Quran text.
const FONTS = { modern: "خط مشرقي واضح (الفاء والقاف المعتادتان، خط «شهرزاد»)", kfgqpc: "خط مصحف مجمع الملك فهد للرواية (فاء وقاف مغربيتان)" };
const SIZES = { s: "صغير", m: "متوسط", l: "كبير", xl: "كبير جدًا" };
function applySettings() {
  document.body.dataset.font = localStorage.getItem("riwayat-font") || "modern";
  document.body.dataset.size = localStorage.getItem("riwayat-size") || "m";
}
applySettings();
function settingsView() {
  const font = document.body.dataset.font, size = document.body.dataset.size;
  const sample = "فَقَالَ لَهُمْ رَسُولُ اُ۬للَّهِ نَاقَةَ اَ۬للَّهِ وَسُقْيَٰهَا";
  view.innerHTML = `<h1>الإعدادات</h1>
    <p class="muted small">تُحفظ على هذا الهاتف.</p>
    <h2>خط المصحف</h2>
    <div class="menu choices">${Object.entries(FONTS).map(([k, t]) => `<label><input type="radio" name="font" value="${k}" ${k === font ? "checked" : ""}>
      <span>${t}<span class="mushaf sample" data-font="${k}">${sample}</span></span></label>`).join("")}</div>
    <h2>حجم نص القرآن</h2>
    <div class="seg">${Object.entries(SIZES).map(([k, t]) => `<button type="button" data-size="${k}" class="${k === size ? "primary" : ""}">${t}</button>`).join("")}</div>
    <p class="mushaf preview">${sample}</p>`;
  view.querySelectorAll("[name=font]").forEach((r) => r.onchange = () => { localStorage.setItem("riwayat-font", r.value); applySettings(); settingsView(); });
  view.querySelectorAll("[data-size]").forEach((b) => b.onclick = () => { localStorage.setItem("riwayat-size", b.dataset.size); applySettings(); settingsView(); });
}

// The KFGQPC fonts draw an Arabic number as the ayah's rosette: no brackets around it (style.css adds them for
// the other font).
const ayahNo = (a) => `<span class="ayah-no">${AR(a.id.split(":")[1])}</span>`;
const opening = (a) => `${esc(a.words.slice(0, 3).map((w) => w.text).join(" "))}${a.words.length > 3 ? "…" : ""} ${ayahNo(a)}`;
const fromTo = (ayahs) => `<p class="fromto">من «${opening(ayahs[0])}» إلى «${opening(ayahs[ayahs.length - 1])}»</p>`;
async function recordList() {
  const scripts = await load("scripts");
  if (!me.consent.training) {
    view.innerHTML = `<h1>تسجيل تلاوات الاختبار</h1><p>التسجيل يحتاج موافقتكم على استعمال التسجيلات لتدريب البرنامج واختباره.</p><p><a href="#/consent">تغيير اختياراتي</a></p>`;
    return;
  }
  const byPassage = {};
  for (const s of scripts.items) (byPassage[s.passage.id] ||= { title: s.passage.title, ayahs: s.passage.ayahs, items: [] }).items.push(s);
  view.innerHTML = `<h1>تسجيل تلاوات الاختبار</h1>
    <div class="note">يُستحب أن تكونوا على وضوء. اختاروا مكانًا هادئًا، وأمسكوا الهاتف على بُعد شبر تقريبًا. كل تسجيل مقطع قصير،
      يُقرأ موصولًا من أوله إلى آخره في تسجيل واحد، كما تقرؤونه عادةً (ابدؤوا بالاستعاذة والبسملة إن كانت عادتكم). نبدأ بالقراءة الصحيحة.</div>
    ${guideLink}
    ${Object.values(byPassage).map((p) => `<h2>${esc(p.title)}</h2>${fromTo(p.ayahs)}${p.items.map((s) => `<a class="card" style="display:block;color:inherit;text-decoration:none" href="#/record/${encodeURIComponent(s.id)}">
      ${recorded(s.id) ? "✓ " : ""}${KIND[s.kind]}</a>`).join("")}`).join("")}`;
}

// A passage counts as recorded while its latest answer points to a recording (deleting it records {deleted: true}).
const recorded = (id) => { const v = latest("record", id)?.value; return v && v.recording != null ? v : null; };

async function recordView(id) {
  const scripts = await load("scripts");
  const s = scripts.items.find((x) => x.id === id);
  if (!s) { location.hash = "#/record"; return; }
  const at = Object.fromEntries(s.mistakes.map((m) => [m.at, m]));
  const text = s.passage.ayahs.map((a) => {
    const skip = at[a.id] && (at[a.id].type === "skip_ayah" || at[a.id].type === "stop_early");
    const words = a.words.map((w) => at[w.id] ? `<span class="mark">${esc(w.text)}</span>` : esc(w.text)).join(" ");
    return `<span class="${skip ? "mark skip" : ""}">${words}</span> ${ayahNo(a)}`;
  }).join(" ");
  const done = recorded(s.id);
  view.innerHTML = `<p><a class="back" href="#/record">القائمة</a></p><h1>${esc(s.passage.title)}: ${KIND[s.kind]}</h1>${fromTo(s.passage.ayahs)}
    <div class="note"><b>${esc(s.what)}</b>${s.mistakes.length ? `<ol class="steps">${s.mistakes.map((m) => `<li>${esc(m.instruction)}</li>`).join("")}</ol>` : ""}</div>
    <p class="mushaf">${text}</p>
    ${done ? `<div class="card done-rec"><b>✓ سجّلتم هذا المقطع</b>
      <audio controls preload="none" src="/api/recordings/${encodeURIComponent(done.recording)}"></audio>
      <p class="muted small">إن سجّلتموه مرة أخرى حلّ التسجيل الجديد محلّ السابق.</p>
      <button class="danger" id="rdel">حذف هذا التسجيل</button></div>` : ""}
    <div id="rec"></div><div id="after"></div>`;
  $("#rdel")?.addEventListener("click", async () => {
    if (!confirm("حذف هذا التسجيل نهائيًا؟")) return;
    try {
      await api(`/api/recordings/${encodeURIComponent(done.recording)}`, { method: "DELETE" });
    } catch (e) { if (!/not found/.test(e.message)) { toast("لم يُحذف: تحقّقوا من الاتصال وأعيدوا المحاولة"); return; } }
    answer("record", s.id, { deleted: true });
    toast("حُذف التسجيل");
    recordView(id);
  });
  recorder($("#rec"), async (blob, dur) => {
    const rid = await uploadRecording(blob, dur, "test", s.id, uid());
    $("#rec").innerHTML = `<p class="muted">أُرسل التسجيل.</p>`;
    const swap = s.mistakes.find((m) => m.type === "swap_word");
    const swapWord = swap && s.passage.ayahs.flatMap((a) => a.words).find((w) => w.id === swap.at);
    $("#after").innerHTML = `${swap ? `<p>ما الكلمة التي قرأتموها مكان «${esc(swapWord?.text)}»؟</p><input type="text" id="swapped">` : ""}
      <p>هل قرأتم كما طُلب؟</p>
      <p><button class="primary" data-as="1">نعم، كما طُلب</button><button data-as="0">لا، اختلف شيء</button></p>
      <textarea id="rnote" placeholder="ما الذي اختلف؟" hidden></textarea><p><button id="rsave" hidden>حفظ</button></p>`;
    const save = (asAsked) => {
      const said = $("#swapped")?.value.trim();
      if (swap && !said) { toast("اكتبوا الكلمة التي قرأتموها مكان الكلمة المعلّمة"); return; }
      answer("record", s.id, { recording: rid, as_asked: asAsked, ...(swap ? { swapped: said } : {}) }, $("#rnote").value);
      location.hash = "#/record";
    };
    $("[data-as='1']").onclick = () => save(true);
    $("[data-as='0']").onclick = () => { $("#rnote").hidden = false; $("#rsave").hidden = false; };
    $("#rsave").onclick = () => save(false);
  });
}

// Job 5: taqlil (docs/specs/2026-12-10-taqlil-recordings.md). Each short ayah is recorded twice by the same voice:
// with taqlil, as the riwayah reads it, and with a plain fath, as Hafs reads it, so the model hears the two side by
// side. A take is the answer «taqlil» of "<ayah>/taqlil" or "<ayah>/fath"; a new take replaces the old one.
const TAKES = [["taqlil", "بالتقليل", "اقرؤوا الآية كما تقرؤونها برواية ورش، بتقليل الكلمات المعلّمة."],
  ["fath", "بالفتح الخالص", "اقرؤوا الآية نفسها، والكلمات المعلّمة وحدها بالفتح الخالص كما يقرؤها حفص، وما سواها برواية ورش."]];
const taqlilTake = (id, take) => { const v = latest("taqlil", `${id}/${take}`)?.value; return v && v.recording != null ? v : null; };
const taqlilDone = (id) => TAKES.every(([t]) => taqlilTake(id, t));
const taqlilText = (it) => it.words.map((w) => w.taqlil ? `<span class="mark">${esc(w.text)}</span>` : esc(w.text)).join(" ")
  + ` <span class="ayah-no">${AR(it.id.split(":")[1])}</span>`;

async function taqlilList() {
  const list = await load("taqlil");
  if (!me.consent.training) {
    view.innerHTML = `<h1>تسجيل كلمات التقليل</h1><p>التسجيل يحتاج موافقتكم على استعمال التسجيلات لتدريب البرنامج واختباره.</p><p><a href="#/consent">تغيير اختياراتي</a></p>`;
    return;
  }
  view.innerHTML = `<h1>تسجيل كلمات التقليل</h1>
    <div class="note">البرنامج لا يميّز بعدُ التقليل من الفتح. ليتعلّمه، يحتاج أن يسمع الصوت نفسه يقرأ الكلمة نفسها بالوجهين.
      في كل آية قصيرة كلمات معلّمة: اقرؤوا الآية مرة <b>بالتقليل</b> كما تقرؤون، ثم مرة <b>بالفتح الخالص</b> في الكلمات المعلّمة وحدها.
      كل تسجيل آية واحدة، في مكان هادئ، والهاتف على بُعد شبر تقريبًا. ولو سجّلتم بعض الآيات فقط فهو نافع.</div>
    ${list.items.map((it) => `<a class="card" style="display:block;color:inherit;text-decoration:none" href="#/taqlil/${encodeURIComponent(it.id)}">
      <b>${esc(it.title)}</b> <span class="muted small">${TAKES.map(([t, label]) => `${taqlilTake(it.id, t) ? "✓" : "○"} ${label}`).join(" · ")}</span>
      <br><span class="mushaf">${taqlilText(it)}</span></a>`).join("")}`;
}

async function taqlilView(id) {
  const list = await load("taqlil");
  const i = list.items.findIndex((x) => x.id === id), it = list.items[i];
  if (!it) { location.hash = "#/taqlil"; return; }
  const next = list.items[i + 1];
  view.innerHTML = `<p><a class="back" href="#/taqlil">القائمة</a></p><h1>${esc(it.title)}</h1>
    <p class="mushaf">${taqlilText(it)}</p>
    ${TAKES.map(([t, label, what]) => { const done = taqlilTake(it.id, t); return `<div class="card">
      <b>${done ? "✓ " : ""}${label}</b><p class="muted">${what}</p>
      ${done ? `<audio controls preload="none" src="/api/recordings/${encodeURIComponent(done.recording)}"></audio>
        <p class="muted small">إن سجّلتموها مرة أخرى حلّ التسجيل الجديد محلّ السابق.</p>` : ""}
      <div id="rec-${t}"></div></div>`; }).join("")}
    ${next ? `<p><a class="card" style="display:block;text-align:center" href="#/taqlil/${encodeURIComponent(next.id)}">الآية التالية: ${esc(next.title)}</a></p>` : ""}`;
  for (const [t] of TAKES) {
    recorder($(`#rec-${t}`), async (blob, dur) => {
      const rid = await uploadRecording(blob, dur, "taqlil", `${it.id}/${t}`, uid());
      answer("taqlil", `${it.id}/${t}`, { recording: rid });
      toast("أُرسل التسجيل");
      taqlilView(id);
    });
  }
}

// Job 4.
// Add to the home screen: Android's own prompt when the browser offers it, else the steps for iPhone (Safari) and
// Android (Chrome). Not shown once the app is opened from its icon.
let installPrompt = null;
addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); installPrompt = e; });
addEventListener("appinstalled", () => { installPrompt = null; localStorage.setItem("riwayat-install-hide", "1"); });
const installed = () => matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
const isIOS = () => /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
function installBox(dismissable) {
  if (installed()) return dismissable ? "" : `<div class="card install"><b>✓ التطبيق على الشاشة الرئيسية</b></div>`;
  if (dismissable && localStorage.getItem("riwayat-install-hide")) return "";
  const steps = isIOS()
    ? ["افتحوا التطبيق في Safari.", "اضغطوا زر المشاركة ⎋ (أو ⋯ ثم «مشاركة»).", "اختاروا «إضافة إلى الشاشة الرئيسية»، ثم افتحوه من أيقونته."]
    : ["افتحوا التطبيق في Chrome.", "اضغطوا ⋮ في أعلى الشاشة.", "اختاروا «إضافة إلى الشاشة الرئيسية» أو «تثبيت التطبيق»، ثم افتحوه من أيقونته."];
  return `<div class="card install" id="install"><b>ضعوا التطبيق على الشاشة الرئيسية</b>
    <p class="muted small">يُفتح من أيقونته كأي تطبيق، بلا شريط المتصفح. أول مرة تُدخلون بريدكم والرمز من جديد.</p>
    ${installPrompt ? `<button class="primary" id="install-now">ثبّتوا التطبيق</button>` : `<ol class="isteps">${steps.map((s) => `<li>${s}</li>`).join("")}</ol>`}
    ${dismissable ? `<button class="small-btn" id="install-hide">لاحقًا</button>` : ""}</div>`;
}
function wireInstall(again) {
  $("#install-now")?.addEventListener("click", async () => {
    installPrompt.prompt();
    await installPrompt.userChoice.catch(() => null);
    installPrompt = null; again();
  });
  $("#install-hide")?.addEventListener("click", () => { localStorage.setItem("riwayat-install-hide", "1"); $("#install").remove(); });
}

const SHARE_ICON = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12M7.5 7.5 12 3l4.5 4.5" /><path d="M8 10H6a1 1 0 0 0-1 1v9a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-9a1 1 0 0 0-1-1h-2" /></svg>`;
// About (as in Tilawati): what the app is, share the project page, feedback on GitHub, the author, the version.
const PAGE = "https://bachkoutou.github.io/riwayat/", REPO = "https://github.com/bachkoutou/riwayat";
async function aboutView() {
  await load("ayahs");
  view.innerHTML = `<div class="about-hero"><img src="/icon.png" alt="" width="88" height="88"><h1>روايات</h1>
      <p>مراجعة روايتي ورش وقالون</p></div>
    <div class="card"><p>نعلّم برنامج متابعة التلاوة روايتي ورش (من طريق الأزرق) وقالون (من طريق أبي نشيط) عن نافع، من الشاطبية كما في مصاحف المدينة، كي تتابع تطبيقاتٌ مثل «تلاوتي» القارئَ بروايته، لا بحفص وحدها.</p>
      <p>ما يكتبه البرنامج مسودة، وأنتم المرجع: كل كلمة تصحّحونها وكل مقطع تسجّلونه يجعله أدقّ. تسجيلاتكم وإجاباتكم لا تُنشر، وتحذفونها متى شئتم.</p></div>
    <button id="share" class="primary wide" type="button">${SHARE_ICON}<span>شاركوا المشروع مع شيخ تعرفونه</span></button>
    <p id="share-note" class="share-note" role="status" hidden></p>
    <div class="feedback">
      <a class="pill" href="${REPO}/issues/new?template=feature.yml" target="_blank" rel="noopener">💡 اقترحوا ميزة</a>
      <a class="pill" href="${REPO}/issues/new?template=bug.yml" target="_blank" rel="noopener">🐞 أبلغوا عن مشكلة</a>
    </div>
    <p class="muted small center">على GitHub، بحساب فيه، وصفحاته علنية. أما تصحيح كلمة أو قاعدة فمكانه هذا التطبيق.</p>
    ${installBox(false)}
    <div class="menu">
      <a href="${PAGE}" target="_blank" rel="noopener">صفحة المشروع: الفكرة والخطوات</a>
      <a href="${REPO}" target="_blank" rel="noopener">الشيفرة على GitHub</a>
    </div>
    <h2 class="menu-title">مشاريعنا الأخرى</h2>
    <div class="menu">
      <a href="https://bachkoutou.github.io/tilawati/" target="_blank" rel="noopener"><span class="project"><img src="/tilawati-icon.png" alt="" width="44" height="44"><span><b>تلاوتي</b><small>يتابعك كلمةً كلمة وأنت تقرأ من حفظك: حفص وورش وقالون</small></span></span></a>
    </div>
    <p class="center">صنعه <bdi>Anis Berejeb</bdi></p>
    <p class="muted small center">مبني على <a href="https://github.com/yazinsai/tilawa" target="_blank" rel="noopener">Tilawa</a> (MIT، والنموذج CC BY 4.0) و<a href="https://github.com/obadx/quran-transcript" target="_blank" rel="noopener">quran-transcript</a> (MIT).
      نص الروايتين من مجمع الملك فهد، والتلاوات من EveryAyah.</p>
    <p class="muted small center" dir="ltr">${esc(contentVersion() || "")}</p>`;
  wireInstall(aboutView);
  const note = $("#share-note");
  const show = (t, ms) => { note.textContent = t; note.hidden = false; setTimeout(() => { note.hidden = true; }, ms); };
  const copy = () => navigator.clipboard?.writeText(PAGE).then(() => show("نُسخ الرابط. ألصقوه حيث شئتم.", 3000), () => show("انسخوا هذا الرابط: " + PAGE, 15000))
    ?? show("انسخوا هذا الرابط: " + PAGE, 15000);
  $("#share").onclick = () => {
    const data = { title: "روايات", text: "روايات: نعلّم برنامج متابعة التلاوة روايتي ورش وقالون، والشيوخ هم المرجع.", url: PAGE };
    if (navigator.share) return navigator.share(data).catch((e) => { if (e?.name !== "AbortError") copy(); });
    copy();
  };
}

async function questionsView() {
  const qs = (await load("questions")).items;
  view.innerHTML = `<h1>أسئلة</h1>${qs.map((q, i) => {
    const cur = latest("question", q.id);
    const chosen = [].concat(cur?.value ?? []);
    const input = q.kind === "text"
      ? `<textarea data-text>${esc(typeof cur?.value === "string" ? cur.value : "")}</textarea>`
      : q.choices.map((c) => `<label class="check"><input type="${q.multi ? "checkbox" : "radio"}" name="${q.id}" value="${esc(c)}" ${chosen.includes(c) ? "checked" : ""}> ${esc(c)}</label>`).join("<br>");
    return `<div class="card" data-q="${q.id}"><p><b>${AR(i + 1)}.</b> ${esc(q.text)}</p>${input}
      ${q.kind === "text" ? "" : `<textarea data-note placeholder="ملاحظة (اختياري)">${esc(cur?.note || "")}</textarea>`}
      <p><button data-save>حفظ</button> <span class="muted">${cur ? "محفوظ" : ""}</span></p></div>`;
  }).join("")}`;
  for (const el of view.querySelectorAll("[data-q]")) {
    const q = qs.find((x) => x.id === el.dataset.q);
    $("[data-save]", el).onclick = () => {
      const value = q.kind === "text" ? $("[data-text]", el).value
        : q.multi ? [...el.querySelectorAll("input:checked")].map((c) => c.value) : el.querySelector("input:checked")?.value ?? null;
      answer("question", q.id, value, $("[data-note]", el)?.value || "");
      $(".muted", el).textContent = "محفوظ";
    };
  }
}

async function adminView() {
  if (!me.admin) { location.hash = "#/"; return; }
  const { people } = await api("/api/admin/progress");
  view.innerHTML = `<h1>الإدارة</h1>
    <p class="muted">لدعوة شخص: أضيفوا بريده في سياسة الدخول (Cloudflare Access). لا يظهر هنا إلا بعد موافقته.</p>
    <table><tr><th>الاسم</th><th>البريد</th><th>الرواية</th><th>الكلمات</th><th>الأوجه</th><th>الأسئلة</th><th>التسجيلات</th><th>الموافقات</th><th></th></tr>
    ${people.map((p) => `<tr><td>${esc(p.name)}</td><td dir="ltr">${esc(p.email)}</td><td>${(p.riwayat || "warsh").split(",").map((r) => RIWAYAT[r]).join("، ")}</td><td>${AR(p.answers.check || 0)}</td><td>${AR(p.answers.riwayat || 0)}</td>
      <td>${AR(p.answers.question || 0)}</td><td>${AR(p.recordings)}</td>
      <td>${p.consent ? `${p.consent.training ? "تدريب" : "—"} / ${p.consent.publish ? "نشر" : "—"} / ${p.consent.credit ? "اسم" : "—"}` : ""}</td>
      <td><button class="danger" data-del="${p.id}">حذف بياناته</button></td></tr>`).join("")}</table>
    <p><button class="primary" id="export">تنزيل كل الإجابات (JSON)</button></p>`;
  $("#export").onclick = async () => {
    const data = await api("/api/admin/export");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 1)], { type: "application/json" }));
    a.download = `riwayat-answers-${data.exported_at.slice(0, 10)}.json`;
    a.click();
  };
  view.querySelectorAll("[data-del]").forEach((b) => b.onclick = async () => {
    if (!b.dataset.sure) { b.dataset.sure = "1"; b.textContent = "اضغطوا مرة أخرى: حذف نهائي"; return; }
    await api("/api/admin/delete", { method: "POST", body: { person: Number(b.dataset.del), what: "all" } });
    adminView();
  });
}

// ------------------------------------------------------------------------------------------------------ router

// The bottom tab bar (an app's, not a web page's): the home page and the five jobs, the current one lit.
function tabs(page) {
  const bar = $("#tabs");
  bar.hidden = !me.consent || me.consent.version !== me.consentVersion || page === "consent";
  document.body.classList.toggle("with-tabs", !bar.hidden);
  $("[data-tab=taqlil]", bar).hidden = riw !== "warsh"; // the taqlil list is Warsh's only (taqlil.json)
  bar.querySelectorAll("a").forEach((a) => a.classList.toggle("on", a.dataset.tab === (page || "home")
    || (a.dataset.tab === "home" && page === "admin")));
}

async function route() {
  const [, page, arg] = (location.hash || "#/").slice(1).split("/").map(decodeURIComponent);
  scrollTo(0, 0);
  tabs(page);
  try {
    if (!me.consent || me.consent.version !== me.consentVersion || page === "consent") return await consentView();
    if ((page === "check" && !(await load("ayahs"))) || (page === "record" && !(await load("scripts")))) return await home();
    if (page === "check") return arg ? await checkView(arg) : await checkIndex();
    if (page === "riwayat") return await riwayatView(arg);
    if (page === "record") return arg ? await recordView(arg) : await recordList();
    if (page === "questions") return await questionsView();
    if (page === "taqlil" && await load("taqlil")) return arg ? await taqlilView(arg) : await taqlilList();
    if (page === "admin") return await adminView();
    if (page === "about") return await aboutView();
    if (page === "settings") return settingsView();
    return await home();
  } catch (e) {
    view.innerHTML = `<p>حدث خطأ: ${esc(e.message)}</p><p><a href="#/">الصفحة الرئيسية</a></p>`;
  }
}

(async () => {
  me = await api("/api/me");
  me.riwayat ||= ["warsh"];
  const saved = localStorage.getItem("riwayat-current");
  setRiwayah(me.riwayat.includes(saved) ? saved : me.riwayat[0]);
  await load("ayahs");
  if (me.consent) { await syncMine(); flush(); }
  netState();
  addEventListener("hashchange", route);
  route();
})();
