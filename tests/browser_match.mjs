// node browser_match.mjs matcher.wasm cuts.bin repeats -> answers as JSON
import { readFileSync } from "node:fs";
import { CUT, loadMatcher } from "../web/match.mjs";

const [wasm, cuts, repeats] = process.argv.slice(2);
const matcher = await loadMatcher(readFileSync(wasm));
const bytes = readFileSync(cuts);
const all = new Float32Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length));
const size = CUT * CUT;
const before = matcher.memoryBytes();
let answers;
for (let r = 0; r < Number(repeats); r++) {
  answers = [];
  for (let at = 0; at < all.length; at += 2 * size)
    answers.push(matcher.match(all.subarray(at, at + size), all.subarray(at + size, at + 2 * size)));
}
console.log(JSON.stringify({
  shift: answers.map((m) => [m.east, m.south]),
  ratio: answers.map((m) => m.ratio),
  score: [...answers.at(-1).score],
  memory_before: before,
  memory_after: matcher.memoryBytes(),
}));
