import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// The review app's About ends with «our other projects»: Tilawati, as its own clear entry (the user's request).
const app = readFileSync(new URL("../public/app.js", import.meta.url), "utf8");
const about = app.slice(app.indexOf("async function aboutView"), app.indexOf("wireInstall(aboutView)"));

test("About lists Tilawati under «our other projects», before the author", () => {
  const at = about.indexOf('<h2 class="menu-title">مشاريعنا الأخرى</h2>');
  assert.ok(at > 0);
  assert.match(about.slice(at), /^<h2 class="menu-title">مشاريعنا الأخرى<\/h2>\s*<div class="menu">\s*<a href="https:\/\/bachkoutou.github.io\/tilawati\/" target="_blank" rel="noopener">/);
  assert.ok(at < about.indexOf("صنعه <bdi>"));
});
