// The first screen: one patch at a time, matched here in the browser.
import { CUT, loadMatcher } from "../match.mjs";
import { clear, gray, overlay, ruler, scores } from "./draw.ts";
import { by, read, readJson } from "./files.ts";
import { moved, reason, survey, verdict } from "./words.ts";

const PX = 0.6;
type Patch = { kind: "survey" | "refused" | "known shift"; raw: [number, number]; offset: [number, number]; answered: boolean;
  south: number | null; bar: number | null; state?: string; inside?: boolean; truth?: number };
type Match = { east: number; south: number; score: Float32Array | null; live: boolean };

const KINDS = {
  survey: "Real ground on the slide, at a survey marker that was used while building the tool.",
  refused: "Real ground on the slide, where the tool gave no answer.",
  "known shift": "A test hill far from the slide. I moved the ground in the second photo myself, so the true shift is known.",
};

export async function startPatches(): Promise<void> {
  const [patches, pixels, matcher] = await Promise.all([
    readJson<Patch[]>("patches.json"),
    read("patches.bin").then((b) => new Uint8Array(b)),
    read("matcher.wasm").then(loadMatcher).catch(() => null),
  ]);
  const size = CUT * CUT, stage = by<HTMLCanvasElement>("stage");
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const photos = (n: number) => [0, 1].map((k) => Float32Array.from(pixels.subarray((2 * n + k) * size, (2 * n + k + 1) * size)));

  function find(n: number, a: Float32Array, b: Float32Array): Match {
    try {
      const m = matcher!.match(a, b);
      return { east: m.east, south: m.south, score: m.score, live: true };
    } catch {
      return { east: patches[n].raw[0], south: patches[n].raw[1], score: null, live: false };
    }
  }

  let shown = 0, frame = 0;
  function show(n: number): void {
    shown = n;
    cancelAnimationFrame(frame);
    const p = patches[n], [a, b] = photos(n), start = performance.now(), m = find(n, a, b), took = performance.now() - start;
    const [ca, cb] = [clear(a), clear(b)];
    Object.assign(stage.dataset, { n: String(n), east: String(m.east), south: String(m.south), live: m.live ? "yes" : "no" });
    by("kind").textContent = KINDS[p.kind];
    const south = m.south * PX - p.offset[1];
    by("say").textContent = p.answered ? moved(south, p.bar!) : reason(p.state!);
    by("who").textContent = p.kind === "known shift" ? "It really moved" : p.kind === "survey" ? "The survey says" : "";
    by("know").textContent = p.truth !== undefined ? survey(p.truth) : p.kind === "survey" ? "Number not shown here" : "";
    by("inside").textContent = p.inside === undefined || !p.answered ? "" : `The ${p.kind === "survey" ? "survey" : "true shift"} is ${verdict(p.inside)}`;
    by("status").textContent = m.live ? `Matched in your browser in ${took < 1 ? "under 1" : Math.round(took)} ms.` : "Saved result: this browser couldn't run the matcher.";
    ruler(by("ruler"), p.answered ? south : null, p.bar, p.truth, p.kind === "survey" ? "survey" : "true shift");
    gray(by("a"), ca);
    gray(by("b"), cb);
    scores(by("score"), m.score);
    const begin = performance.now();
    const step = (now: number) => {
      const t = calm.matches ? 1 : Math.min(1, Math.max(0, (now - begin - 250) / 900)), eased = t * t * (3 - 2 * t);
      overlay(stage, ca, cb, m.east * eased, m.south * eased);
      if (t < 1) frame = requestAnimationFrame(step);
      else stage.dataset.drawn = String(n);
    };
    step(begin);
  }

  by("many").textContent = String(patches.length);
  by<HTMLButtonElement>("next").onclick = () => show((shown + 1) % patches.length);
  by<HTMLButtonElement>("refused").onclick = () => {
    for (let k = 1; k <= patches.length; k++) if (!patches[(shown + k) % patches.length].answered) return show((shown + k) % patches.length);
  };
  show(0);

  const [a, b] = photos(0), [ca, cb] = [clear(a), clear(b)], m = find(0, a, b), step = <T extends Element>(name: string) => document.querySelector<T>(`[data-step="${name}"]`)!;
  gray(step("photos"), ca);
  gray(step("photos"), cb, CUT + 4);
  overlay(step("before"), ca, cb, 0, 0);
  scores(step("score"), m.score);
  overlay(step("after"), ca, cb, m.east, m.south);
  ruler(step("ruler"), patches[0].south, patches[0].bar);
  const [east, south] = patches[0].offset.map((v) => `${Math.abs(v).toFixed(1)} m`);
  by("offset").textContent = `${east} ${patches[0].offset[0] > 0 ? "east" : "west"} and ${south} ${patches[0].offset[1] > 0 ? "south" : "north"}`;
}

/** The markers used while building: how far off the tool was, against its bar. */
export async function drawErrors(): Promise<void> {
  const rows = await readJson<{ off: number; bar: number }[]>("errors.json");
  const svg = by<SVGSVGElement>("errors"), row = 20, high = 20 + rows.length * row, x = (m: number) => 240 + m * 130;
  svg.setAttribute("viewBox", `0 0 480 ${high + 28}`);
  const marks = [-1.5, -1, -0.5, 0, 0.5, 1, 1.5].map((m) => `<line x1="${x(m)}" x2="${x(m)}" y1="8" y2="${high}" stroke="${m ? "#444" : "#8a8a8a"}"/>` +
    (Number.isInteger(m) ? `<text x="${x(m)}" y="${high + 20}" text-anchor="middle">${m === 0 ? "exactly right" : m < 0 ? "1 m too far north" : "1 m too far south"}</text>` : ""));
  svg.innerHTML = marks.join("") + rows.map(({ off, bar }, i) => {
    const y = 20 + i * row, out = Math.abs(off) > bar;
    return `<g><title>${Math.abs(off).toFixed(2)} m off, error bar ${bar.toFixed(2)} m</title><line x1="${x(-bar)}" x2="${x(bar)}" y1="${y}" y2="${y}" stroke="#bdbdbd" stroke-width="2"/>` +
      `<circle cx="${x(off)}" cy="${y}" r="5" fill="${out ? "#262626" : "#f0f0f0"}" stroke="${out ? "#f2a93b" : "#262626"}" stroke-width="${out ? 3 : 2}"/>` +
      (out ? `<text x="${x(off) + (off < 0 ? -10 : 10)}" y="${y - 9}" text-anchor="middle">outside</text>` : "") + "</g>";
  }).join("");
}
