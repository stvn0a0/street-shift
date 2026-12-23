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

function tell(p: Patch, south: number | null): void {
  by("kind").textContent = KINDS[p.kind];
  by("say").textContent = south !== null ? moved(south, p.bar!) : reason(p.state!);
  by("who").textContent = p.kind === "known shift" ? "It really moved" : p.kind === "survey" ? "The survey says" : "";
  by("know").textContent = p.truth !== undefined ? survey(p.truth) : p.kind === "survey" ? "Number not shown here" : "";
  by("inside").textContent = p.inside === undefined || !p.answered ? "" : `The ${p.kind === "survey" ? "survey" : "true shift"} is ${verdict(p.inside)}`;
  ruler(by("ruler"), south, p.bar, p.truth, p.kind === "survey" ? "survey" : "true shift");
}

export async function startPatches(): Promise<void> {
  const [pixelsComing, matcherComing] = [read("patches.bin"), read("matcher.wasm").then(loadMatcher).catch(() => null)];
  pixelsComing.catch(() => {}); // reported below, once it is waited for
  const patches = await readJson<Patch[]>("patches.json");
  by("many").textContent = String(patches.length);
  tell(patches[0], patches[0].south); // the saved answer, while the photos are on their way
  const [pixels, matcher] = [new Uint8Array(await pixelsComing), await matcherComing];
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
    tell(p, p.answered ? m.south * PX - p.offset[1] : null);
    by("score-says").textContent = m.score ? "Match scores, centered on the best shift" : "No scores without the live match";
    by("status").textContent = m.live ? `Matched in your browser in ${took < 1 ? "under 1" : Math.round(took)} ms.` : "Saved result: this browser couldn't run the matcher.";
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

/** The markers used while building: how far off the tool was, as a share of its bar. */
export async function drawErrors(): Promise<void> {
  const shares = await readJson<number[]>("errors.json");
  const svg = by<SVGSVGElement>("errors"), row = 17, high = 12 + shares.length * row, x = (v: number) => 180 + v * 68;
  svg.setAttribute("viewBox", `0 0 360 ${high + 26}`);
  svg.innerHTML = `<rect x="${x(-1)}" y="0" width="${x(1) - x(-1)}" height="${high}" fill="#4a4a4a"/><line x1="180" x2="180" y1="0" y2="${high}" stroke="#8f8f8f"/>` +
    shares.map((v, i) => {
      const y = 14 + i * row, out = Math.abs(v) > 1;
      return `<g><title>Off by ${Math.round(Math.abs(v) * 100)}% of its error bar</title><circle cx="${x(v)}" cy="${y}" r="5" fill="${out ? "#262626" : "#f0f0f0"}" stroke="${out ? "#f2a93b" : "#4a4a4a"}" stroke-width="${out ? 3 : 2}"/>` +
        (out ? `<text x="${x(v)}" y="${y + 22}" text-anchor="middle">outside</text>` : "") + "</g>";
    }).join("") +
    `<text x="0" y="${high + 18}">too far north</text><text x="180" y="${high + 18}" text-anchor="middle">inside the bar</text><text x="360" y="${high + 18}" text-anchor="end">too far south</text>`;
}
