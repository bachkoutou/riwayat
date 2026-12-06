// Re-reads manifests written before the engine's one-word blips were told apart from the reciter going back
// (cut-lib.mjs cleanHeard): a "repeat" whose go-backs were all blips becomes ok. No audio is needed.
// Usage: node scripts/rejudge.mjs MANIFEST.tsv...
import { readFile, writeFile } from "node:fs/promises";
import { cleanHeard } from "./cut-lib.mjs";

for (const file of process.argv.slice(2)) {
  const [head, ...lines] = (await readFile(file, "utf8")).trimEnd().split("\n");
  const col = Object.fromEntries(head.split("\t").map((c, i) => [c, i]));
  let changed = 0;
  const out = lines.map((line) => {
    const f = line.split("\t");
    const heard = f[col.heard];
    if (!heard || !heard.includes(",")) return line;
    const clean = cleanHeard(heard);
    const runs = clean.split(",").map((x) => x.split("-").map(Number));
    const back = runs.slice(1).map((r, i) => `goes back from word ${runs[i][1]} to ${r[0]}`);
    const other = (f[col.reason] || "").split("; ").filter((r) => r && !r.startsWith("goes back"));
    f[col.heard] = clean;
    if (f[col.status] !== "check") f[col.status] = back.length ? "repeat" : "ok";
    f[col.reason] = [...other, ...back].join("; ");
    const next = f.join("\t");
    if (next !== line) changed++;
    return next;
  });
  await writeFile(file, [head, ...out].join("\n") + "\n");
  console.log(`${file}: ${changed} rows changed`);
}
