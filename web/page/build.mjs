// Joins the page's scripts into one file: node web/page/build.mjs <output>. The types are only taken out, not checked.
import { readFileSync, writeFileSync } from "node:fs";
import { stripTypeScriptTypes } from "node:module";

const here = new URL(".", import.meta.url);
const parts = ["../match.mjs", "words.ts", "files.ts", "draw.ts", "patches.ts", "map.ts", "main.ts"].map((name) => {
  const text = readFileSync(new URL(name, here), "utf8");
  const code = name.endsWith(".ts") ? stripTypeScriptTypes(text) : text;
  const plain = code.replace(/^import .*\n/gm, "").replace(/^export /gm, "");
  return `{ // ${name}\n${plain}}`;
});
// Every file keeps its own block, and what it exports is handed over by name.
const names = [["CUT", "SIDE", "loadMatcher"], ["moved", "survey", "reason", "verdict"], ["read", "readJson", "by"],
  ["clear", "gray", "overlay", "scores", "ruler"], ["startPatches", "drawErrors"], ["startMap"], []];
const all = names.flat();
writeFileSync(process.argv[2], `const page = {};\n` + parts.map((p, i) => {
  const mine = names[i], need = all.filter((n) => !mine.includes(n) && names.slice(0, i).flat().includes(n) && new RegExp(`\\b${n}\\b`).test(p));
  return p.replace("\n", `\n${need.length ? `const { ${need.join(", ")} } = page;\n` : ""}`).replace(/\}$/, `${mine.length ? `Object.assign(page, { ${mine.join(", ")} });\n` : ""}}`);
}).join("\n") + "\n");
