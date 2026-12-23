// The pictures of one patch: the two photos in red and cyan, the scores, and the ruler.
import { CUT, SIDE } from "../match.mjs";

export type Photo = Float32Array;

/** Stretches a patch so dark photos can be read. The matcher still gets the photo as it was. */
export function clear(p: Photo): Float32Array {
  const sorted = Float32Array.from(p).sort();
  const low = sorted[Math.floor(p.length * 0.01)], high = sorted[Math.floor(p.length * 0.99)];
  return p.map((v) => Math.min(255, Math.max(0, ((v - low) / Math.max(high - low, 1)) * 255)));
}

function paint(canvas: HTMLCanvasElement, side: number, color: (x: number, y: number) => [number, number, number], left = 0, whole = true): void {
  const small = new ImageData(side, side);
  for (let y = 0, at = 0; y < side; y++)
    for (let x = 0; x < side; x++, at += 4) {
      const [r, g, b] = color(x, y);
      small.data[at] = r; small.data[at + 1] = g; small.data[at + 2] = b; small.data[at + 3] = 255;
    }
  const pen = canvas.getContext("2d")!;
  if (canvas.width === side || !whole) { pen.putImageData(small, left, 0); return; }
  const sheet = document.createElement("canvas");
  sheet.width = sheet.height = side;
  sheet.getContext("2d")!.putImageData(small, 0, 0);
  pen.imageSmoothingEnabled = side === CUT;
  pen.drawImage(sheet, 0, 0, canvas.width, canvas.height);
}

export function gray(canvas: HTMLCanvasElement, p: Float32Array, left = 0): void {
  paint(canvas, CUT, (x, y) => { const v = p[y * CUT + x]; return [v, v, v]; }, left, false);
}

/** 2022 in red with 2024 in cyan on top, moved back by (east, south) pixels. */
export function overlay(canvas: HTMLCanvasElement, a: Float32Array, b: Float32Array, east: number, south: number): void {
  const x0 = Math.floor(east), y0 = Math.floor(south), u = east - x0, v = south - y0;
  const at = (x: number, y: number) => b[y * CUT + x];
  paint(canvas, CUT, (x, y) => {
    const s = x + x0, t = y + y0;
    if (s < 0 || t < 0 || s >= CUT - 1 || t >= CUT - 1) return [51, 51, 51]; // no 2024 photo here
    const cyan = (at(s, t) * (1 - u) + at(s + 1, t) * u) * (1 - v) + (at(s, t + 1) * (1 - u) + at(s + 1, t + 1) * u) * v;
    return [a[y * CUT + x], cyan, cyan];
  });
}

export function scores(canvas: HTMLCanvasElement, score: Float32Array | null): void {
  const pen = canvas.getContext("2d")!;
  if (!score) { pen.clearRect(0, 0, canvas.width, canvas.height); return; }
  let low = Infinity, high = -Infinity, best = 0;
  score.forEach((v, i) => { low = Math.min(low, v); if (v > high) { high = v; best = i; } });
  paint(canvas, SIDE, (x, y) => { const v = ((score[y * SIDE + x] - low) / (high - low || 1)) ** 1.6 * 255; return [v, v, v]; });
  const cell = canvas.width / SIDE, bx = best % SIDE, by = Math.floor(best / SIDE);
  pen.strokeStyle = "#f2a93b";
  pen.lineWidth = Math.max(1, cell / 2);
  pen.strokeRect((bx - 2) * cell + pen.lineWidth / 2, (by - 2) * cell + pen.lineWidth / 2, 5 * cell - pen.lineWidth, 5 * cell - pen.lineWidth);
}

/** North to the left, south to the right: the error bar, the answer, and what is known about this place. */
export function ruler(svg: SVGSVGElement, south: number | null, bar: number | null, truth?: number, name = ""): void {
  const [low, high] = [-6, 8], x = (m: number) => 12 + ((Math.min(high, Math.max(low, m)) - low) / (high - low)) * 336;
  let marks = `<line x1="12" x2="348" y1="42" y2="42" stroke="#8f8f8f"/>`;
  for (let m = low; m <= high; m += 2) {
    const [at, anchor, word] = m === low ? [0, "start", "6 m north"] : m === high ? [360, "end", "8 m south"] : [x(m), "middle", m === low + 2 || m === high - 2 ? "" : String(Math.abs(m))];
    marks += `<line x1="${x(m)}" x2="${x(m)}" y1="42" y2="${m ? 47 : 52}" stroke="${m ? "#8f8f8f" : "#f0f0f0"}"/><text x="${at}" y="66" text-anchor="${anchor}">${word}</text>`;
  }
  if (south !== null && bar !== null)
    marks += `<line x1="${x(south - bar)}" x2="${x(south + bar)}" y1="26" y2="26" stroke="#f0f0f0" stroke-width="3"/><circle cx="${x(south)}" cy="26" r="6" fill="#f0f0f0"/>`;
  if (truth !== undefined)
    marks += `<path d="M${x(truth)} 16 l-6 -11 h12 z" fill="#f2a93b"/><text x="${x(truth) + (truth > 3 ? -11 : 11)}" y="13" text-anchor="${truth > 3 ? "end" : "start"}">${name}</text>`;
  svg.innerHTML = marks;
}
