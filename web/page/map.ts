// The map: two photos, the answers on top, and the place that was tapped.
import { by, read, readJson } from "./files.ts";
import { moved, reason } from "./words.ts";

type Cells = { width: number; height: number; step: number; x: number[]; y: number[]; state: string[];
  south: (number | null)[]; south_bar: (number | null)[]; east: (number | null)[]; east_bar: (number | null)[] };
const STILL = [128, 128, 128], PLUS = [242, 169, 59], MINUS = [143, 134, 240], FULL_M = 6, SQUARE = 64; // 77 m, in map pixels

function shade(meters: number): string {
  const t = Math.min(1, Math.abs(meters) / FULL_M), to = meters > 0 ? PLUS : MINUS;
  return `rgb(${STILL.map((v, i) => Math.round(v + (to[i] - v) * t)).join(" ")})`;
}

function hatch(pen: CanvasRenderingContext2D): CanvasPattern {
  const tile = document.createElement("canvas");
  tile.width = tile.height = 8;
  const t = tile.getContext("2d")!;
  t.strokeStyle = "#f0f0f0";
  t.lineWidth = 1.2;
  t.beginPath();
  for (const k of [-8, 0, 8]) { t.moveTo(k, 8); t.lineTo(k + 8, 0); }
  t.stroke();
  return pen.createPattern(tile, "repeat")!;
}

async function picture(name: string): Promise<HTMLImageElement> {
  const img = new Image();
  img.src = URL.createObjectURL(new Blob([await read(name)], { type: "image/webp" }));
  await img.decode();
  return img;
}

/** The middle of the square nearest to v, kept at least one step inside the picture. first is the middle of any square. */
export function onGrid(v: number, first: number, step: number, size: number): number {
  const low = Math.ceil((step - first) / step), high = Math.floor((size - step - first) / step);
  return first + Math.min(high, Math.max(low, Math.round((v - first) / step))) * step;
}

export async function startMap(): Promise<void> {
  const [cells, before, after] = await Promise.all([readJson<Cells>("map.json"), picture("2022.webp"), picture("2024.webp")]);
  const map = by<HTMLCanvasElement>("map"), way = by<HTMLSelectElement>("way"), years = by<HTMLInputElement>("years");
  const { width, height, step } = cells, find = new Map(cells.x.map((x, i) => [`${x},${cells.y[i]}`, i]));
  let zoom = 1, left = 0, top = 0, chosen: [number, number] | null = null, layer: HTMLCanvasElement | null = null;

  const values = () => way.value === "east-west" ? [cells.east, cells.east_bar] : [cells.south, cells.south_bar];

  function drawLayer(): void { // half the map's size is plenty for squares of 16 pixels
    if (way.value === "none") { layer = null; return; }
    layer = document.createElement("canvas");
    layer.width = width / 2; layer.height = height / 2;
    const pen = layer.getContext("2d")!, stripes = hatch(pen), [meters] = values(), side = step / 2;
    cells.x.forEach((x, i) => {
      const v = meters[i], at = [x / 2 - side / 2, cells.y[i] / 2 - side / 2] as const;
      pen.globalAlpha = v === null ? 0.55 : 0.62;
      pen.fillStyle = v === null ? stripes : shade(v);
      pen.fillRect(...at, side, side);
    });
  }

  function draw(): void {
    const wide = map.clientWidth, sharp = Math.min(devicePixelRatio, 2);
    if (map.width !== Math.round(wide * sharp)) { map.width = Math.round(wide * sharp); map.height = Math.round(wide * sharp * height / width); }
    const seen = width / zoom, tall = height / zoom, scale = map.width / seen, pen = map.getContext("2d")!;
    left = Math.min(width - seen, Math.max(0, left));
    top = Math.min(height - tall, Math.max(0, top));
    map.classList.toggle("close", zoom > 1);
    pen.setTransform(1, 0, 0, 1, 0, 0);
    pen.drawImage(after, left, top, seen, tall, 0, 0, map.width, map.height);
    const part = Number(years.value) / 100;
    if (part > 0) { // 2022 lies left of the line, 2024 right of it
      pen.drawImage(before, left, top, seen * part, tall, 0, 0, map.width * part, map.height);
      if (part < 1) { pen.fillStyle = "#f0f0f0"; pen.fillRect(map.width * part - 1, 0, 2, map.height); }
    }
    if (layer) pen.drawImage(layer, left / 2, top / 2, seen / 2, tall / 2, 0, 0, map.width, map.height);
    if (chosen) {
      const [x, y] = [(chosen[0] - left) * scale, (chosen[1] - top) * scale], side = SQUARE * scale;
      for (const [color, line] of [["#1c1c1c", 5], ["#ffffff", 2]] as const) {
        pen.strokeStyle = color;
        pen.lineWidth = line * sharp;
        pen.strokeRect(x - side / 2, y - side / 2, side, side);
      }
    }
  }

  const nearest = (x: number, y: number): [number, number] => {
    const [x0, y0] = [cells.x[0] % step, cells.y[0] % step];
    return [Math.round((x - x0) / step) * step + x0, Math.round((y - y0) / step) * step + y0];
  };

  function tell(): void {
    if (!chosen) return;
    const i = find.get(chosen.join(",")), [meters, bars] = values(), east = way.value === "east-west";
    map.dataset.at = chosen.join(",");
    by("reading").textContent = i === undefined ? reason("outside")
      : meters[i] !== null ? `This 77 m square moved ${moved(meters[i]!, bars[i]!, east ? "east-west" : "north-south")}${east ? " (rough)" : ""}`
      : east ? "Cannot tell east from west here" : reason(cells.state[i]);
    draw();
  }

  function closer(by: number, x = 0.5, y = 0.5): void { // keeps the point at (x, y) of the view where it is
    const most = Math.max(1, (2 * width) / map.clientWidth), next = Math.min(most, Math.max(1, zoom * by));
    left += (width / zoom - width / next) * x;
    top += (height / zoom - height / next) * y;
    zoom = next;
    draw();
  }

  const fingers = new Map<number, PointerEvent>();
  let dragged = false;
  const place = (e: PointerEvent | WheelEvent) => { const r = map.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
  map.onpointerdown = (e) => { fingers.set(e.pointerId, e); if (fingers.size === 1) dragged = false; else dragged = true; map.setPointerCapture(e.pointerId); };
  map.onpointermove = (e) => {
    const was = fingers.get(e.pointerId);
    if (!was) return;
    const other = [...fingers.values()].find((f) => f.pointerId !== e.pointerId);
    if (other) {
      const far = (p: PointerEvent) => Math.hypot(p.clientX - other.clientX, p.clientY - other.clientY);
      const [x, y] = place(e), [u, v] = place(other);
      closer(far(e) / Math.max(1, far(was)), (x + u) / 2, (y + v) / 2);
    } else {
      if (!dragged && Math.hypot(e.clientX - was.clientX, e.clientY - was.clientY) < 6) return;
      dragged = true;
      left -= ((e.clientX - was.clientX) / map.clientWidth) * (width / zoom);
      top -= ((e.clientY - was.clientY) / map.clientHeight) * (height / zoom);
      draw();
    }
    fingers.set(e.pointerId, e);
  };
  map.onpointerup = (e) => {
    if (fingers.delete(e.pointerId) && !dragged) {
      const [x, y] = place(e);
      chosen = nearest(left + (x * width) / zoom, top + (y * height) / zoom);
      tell();
    }
  };
  map.onpointercancel = (e) => fingers.delete(e.pointerId);
  map.addEventListener("wheel", (e) => { // a plain wheel still scrolls the page; a trackpad pinch arrives with ctrlKey
    if (!e.ctrlKey) return;
    e.preventDefault();
    const [x, y] = place(e);
    closer(Math.exp(-e.deltaY / 200), x, y);
  }, { passive: false });
  map.onkeydown = (e) => {
    const go = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (e.key === "+" || e.key === "=") closer(1.5);
    else if (e.key === "-") closer(1 / 1.5);
    else if (go) {
      const [x, y] = chosen ?? nearest(width / 2, height / 2);
      chosen = [onGrid(x + go[0] * step, cells.x[0], step, width), onGrid(y + go[1] * step, cells.y[0], step, height)];
      const [seen, tall] = [width / zoom, height / zoom];
      if (chosen[0] < left || chosen[0] > left + seen) left = chosen[0] - seen / 2;
      if (chosen[1] < top || chosen[1] > top + tall) top = chosen[1] - tall / 2;
      tell();
    } else return;
    e.preventDefault();
  };
  const press = (by: number) => { // toward the chosen place if it can be seen, or else the middle
    const [x, y] = chosen ? [((chosen[0] - left) * zoom) / width, ((chosen[1] - top) * zoom) / height] : [0.5, 0.5];
    if (x >= 0 && x <= 1 && y >= 0 && y <= 1) closer(by, x, y); else closer(by);
  };
  by<HTMLButtonElement>("closer").onclick = () => press(1.5);
  by<HTMLButtonElement>("farther").onclick = () => press(1 / 1.5);
  years.oninput = draw;
  way.onchange = () => { drawLayer(); key(way.value); tell(); draw(); };
  addEventListener("resize", draw);

  by("reading").textContent = "Tap the ground to see how far it moved.";
  drawLayer();
  key(way.value);
  draw();
  map.dataset.ready = "yes";
}

function key(way: string): void {
  const [minus, plus] = way === "east-west" ? ["west", "east"] : ["north", "south"];
  by("key").innerHTML = way === "none" ? "" :
    `<span>${FULL_M} m ${minus}<canvas width="180" height="14"></canvas>${FULL_M} m or more ${plus}</span><span><canvas width="28" height="14"></canvas>cannot tell</span>`;
  const [scale, stripes] = by("key").querySelectorAll("canvas");
  if (!scale) return;
  const pen = scale.getContext("2d")!, other = stripes.getContext("2d")!;
  for (let x = 0; x < 180; x++) { pen.fillStyle = shade(((x - 90) / 90) * FULL_M); pen.fillRect(x, 0, 1, 14); }
  other.fillStyle = "#6a6a6a"; other.fillRect(0, 0, 28, 14);
  other.fillStyle = hatch(other); other.fillRect(0, 0, 28, 14);
}
