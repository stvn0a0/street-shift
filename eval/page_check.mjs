// Opens the built page in Edge and uses it like a visitor: node eval/page_check.mjs [folder for screenshots]
// The page that is online, against the files in site/: PAGE=https://shift.stvn0a0.dev/ node eval/page_check.mjs
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdtemp, readFile, rm, writeFile, mkdir } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, extname } from "node:path";
import { moved, reason, survey, verdict } from "../web/page/words.ts";

const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".wasm": "application/wasm", ".webp": "image/webp", ".json": "application/json" };
const shots = process.argv[2];
const asked = [];
const guard = Object.fromEntries((await readFile("site/_headers", "utf8")).split("\n").filter((l) => l.startsWith("  ")).map((l) => [l.slice(2, l.indexOf(": ")), l.slice(l.indexOf(": ") + 2)]));
let slow = 0;
const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
const server = createServer(async (req, res) => {
  const name = req.url === "/" ? "index.html" : req.url.slice(1);
  asked.push(name);
  if (name === "patches.bin") await wait(slow);
  try {
    const body = await readFile(join("site", name));
    res.writeHead(200, { ...guard, "content-type": TYPES[extname(name)] ?? "application/octet-stream" }).end(body);
  } catch { res.writeHead(404).end(); }
}).listen(0, "127.0.0.1");
await new Promise((ok) => server.once("listening", ok));
const home = process.env.PAGE ?? `http://127.0.0.1:${server.address().port}/`;

let failed = 0;
const check = (ok, what) => { if (!ok) failed++; console.log(`${ok ? "ok  " : "FAIL"} ${what}`); };

const profile = await mkdtemp(join(tmpdir(), "page-check-"));
const edge = spawn(EDGE, ["--headless=new", "--disable-gpu", "--no-first-run", `--user-data-dir=${profile}`, "--remote-debugging-port=0", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const address = await new Promise((ok, no) => {
  let text = "";
  edge.stderr.on("data", (d) => { text += d; const m = text.match(/ws:\/\/[^\s]+/); if (m) ok(m[0]); });
  setTimeout(() => no(new Error("Edge didn't start")), 20000).unref();
});
const socket = new WebSocket(address);
await new Promise((ok) => (socket.onopen = ok));
const waiting = new Map(), errors = [], outside = [];
let count = 0;
socket.onmessage = ({ data }) => {
  const m = JSON.parse(data);
  if (waiting.has(m.id)) { const { ok, no } = waiting.get(m.id); waiting.delete(m.id); m.error ? no(new Error(m.error.message)) : ok(m.result); }
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error") errors.push(m.params.entry.text);
  if (m.method === "Network.requestWillBeSent" && !/^(data|blob|about|file):/.test(m.params.request.url) && !m.params.request.url.startsWith(home)) outside.push(m.params.request.url);
};

async function open(width, height, { url = home, before = "", phone = false, scale = 1 } = {}) {
  const send = (sessionId) => (method, params = {}) => new Promise((ok, no) => { waiting.set(++count, { ok, no }); socket.send(JSON.stringify({ id: count, method, params, sessionId })); });
  const { targetId } = await send()("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await send()("Target.attachToTarget", { targetId, flatten: true });
  const tell = send(sessionId);
  await Promise.all(["Page.enable", "Runtime.enable", "Network.enable", "Log.enable"].map((m) => tell(m)));
  await tell("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: scale, mobile: phone });
  if (before) await tell("Page.addScriptToEvaluateOnNewDocument", { source: before });
  await tell("Page.navigate", { url });
  const run = async (code) => {
    const r = await tell("Runtime.evaluate", { expression: code, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result.value;
  };
  const until = async (code, what) => { for (let i = 0; i < 100; i++) { if (await run(code).catch(() => false)) return true; await wait(100); } check(false, `${what} (gave up after 10 s)`); return false; };
  const click = async (x, y) => { for (const type of ["mousePressed", "mouseReleased"]) await tell("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 }); };
  const key = async (key) => { for (const type of ["keyDown", "keyUp"]) await tell("Input.dispatchKeyEvent", { type, key, code: key }); };
  const shot = async (name, full = false) => {
    if (!shots) return;
    await mkdir(shots, { recursive: true });
    const { data } = await tell("Page.captureScreenshot", { format: "png", captureBeyondViewport: full });
    await writeFile(join(shots, `${name}.png`), Buffer.from(data, "base64"));
  };
  const pinch = async (x, y) => {
    await tell("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 2 });
    const touch = (type, apart) => tell("Input.dispatchTouchEvent", { type, touchPoints: apart === null ? [] : [{ x: x - apart, y, id: 0 }, { x: x + apart, y, id: 1 }] });
    await touch("touchStart", 30);
    for (let apart = 35; apart <= 100; apart += 5) { await touch("touchMove", apart); await wait(20); }
    await touch("touchEnd", null);
    await wait(200);
  };
  return { run, until, click, pinch, key, shot, close: () => send()("Target.closeTarget", { targetId }) };
}

const TEXT = (id) => `document.getElementById("${id}").textContent.trim()`;
const patches = JSON.parse(await readFile("site/patches.json", "utf8"));
const map = JSON.parse(await readFile("site/map.json", "utf8"));

function wanted(p) {
  const say = p.answered ? moved(p.south, p.bar) : reason(p.state);
  const know = p.truth !== undefined ? survey(p.truth) : "";
  return { say, know, inside: p.answered && p.inside !== undefined ? verdict(p.inside) : "" };
}

async function firstScreen(width, height, phone) {
  asked.length = 0;
  const page = await open(width, height, { phone, scale: phone ? 2 : 1 });
  if (!await page.until(`document.getElementById("stage")?.dataset.live === "yes"`, `${width}: a live match`)) return page;
  check(!asked.some((n) => n.endsWith(".webp")) || !phone, `${width}: map photos wait until the map is near`);
  await wait(1500);
  await page.shot(`first-${width}`);
  let gap = 0, wrong = [];
  for (let i = 0; i < patches.length; i++) {
    const now = JSON.parse(await page.run(`JSON.stringify({ ...document.getElementById("stage").dataset, say: ${TEXT("say")}, know: ${TEXT("know")}, inside: ${TEXT("inside")} })`));
    const p = patches[i], w = wanted(p);
    gap = Math.max(gap, Math.abs(now.east - p.raw[0]), Math.abs(now.south - p.raw[1]));
    if (+now.n !== i || now.say !== w.say || !now.know.includes(w.know) || !now.inside.includes(w.inside) || (!w.inside && now.inside)) wrong.push([i, now, w]);
    await page.run(`document.getElementById("next").click()`);
  }
  check(gap < 0.01, `${width}: the live match agrees with the saved one on ${patches.length} patches, largest gap ${gap.toExponential(1)} pixel`);
  check(!wrong.length, `${width}: every patch shows its own sentences ${wrong.length ? JSON.stringify(wrong[0]) : ""}`);
  check(await page.run(`document.getElementById("stage").dataset.n`) === "0", `${width}: after the last patch comes the first`);
  await page.run(`for (let i = 0; i < 10; i++) document.getElementById("next").click()`);
  await wait(1500);
  const settled = JSON.parse(await page.run(`JSON.stringify({ n: document.getElementById("stage").dataset.n, drawn: document.getElementById("stage").dataset.drawn, say: ${TEXT("say")} })`));
  check(settled.n === "10" && settled.drawn === "10" && settled.say === wanted(patches[10]).say, `${width}: after ten quick presses the picture and the words are of the same patch`);
  await page.run(`document.getElementById("refused").click()`);
  check((await page.run(TEXT("say"))).startsWith("Cannot tell"), `${width}: "Show one it refused" does`);
  await wait(1200);
  await page.shot(`refused-${width}`);
  check(await page.run(`document.documentElement.scrollWidth <= innerWidth`), `${width}: nothing is wider than the screen`);
  console.log(`     time per match here: ${await page.run(TEXT("status"))}`);
  return page;
}

async function theMap(page, width) {
  await page.run(`document.getElementById("map").scrollIntoView({ block: "center" })`);
  if (!await page.until(`document.getElementById("map").dataset.ready === "yes"`, `${width}: the map loads`)) return;
  check(await page.run(`(() => { const r = document.getElementById("map").getBoundingClientRect(); return Math.abs(r.width / r.height - ${map.width / map.height}) < 0.01 && r.height < innerHeight; })()`), `${width}: the map has its right shape and fits the window`);
  const spot = async (i) => {
    const r = JSON.parse(await page.run(`JSON.stringify(document.getElementById("map").getBoundingClientRect())`));
    return [r.left + (map.x[i] + 0.5) / map.width * r.width, r.top + (map.y[i] + 0.5) / map.height * r.height];
  };
  const said = async (i) => { await page.click(...await spot(i)); await wait(50); return page.run(TEXT("reading")); };
  // On a phone a square is about 2 pixels wide, so there a tap may land on the one next to it.
  const at = new Map(map.x.map((x, i) => [`${x},${map.y[i]}`, i])), reach = width < 600 ? [-1, 0, 1] : [0];
  const near = (i) => reach.flatMap((d) => reach.map((r) => at.get(`${map.x[i] + r * map.step},${map.y[i] + d * map.step}`))).filter((j) => j !== undefined);
  const words = (i) => map.south[i] !== null ? `This 77 m square moved ${moved(map.south[i], map.south_bar[i])}` : reason(map.state[i]);
  const middle = map.x.length >> 1, answered = map.state.indexOf("answer", middle);
  for (const state of ["answer", "alike", "neighbors", "unsure", "far"]) {
    const i = map.state.indexOf(state, middle), got = await said(i);
    check(near(i).some((j) => words(j) === got), `${width}: tapping a place with "${state}" says: ${got}`);
  }
  const r = JSON.parse(await page.run(`JSON.stringify(document.getElementById("map").getBoundingClientRect())`));
  await page.click(r.left + 4, r.bottom - 4); await wait(50);
  check((await page.run(TEXT("reading"))) === "Not measured here", `${width}: tapping outside says "Not measured here"`);
  await page.run(`document.getElementById("map").focus()`);
  const before = await page.run(`document.getElementById("map").dataset.at`);
  for (let i = 0; i < 6; i++) await page.key(i % 2 ? "ArrowUp" : "ArrowRight");
  const after = await page.run(`document.getElementById("map").dataset.at`);
  check(before !== after, `${width}: the arrow keys move the chosen place`);
  await said(answered);
  await page.run(`{ const m = document.getElementById("way"); m.value = "east-west"; m.dispatchEvent(new Event("change", { bubbles: true })); }`);
  check(/rough|Cannot tell/.test(await page.run(TEXT("reading"))), `${width}: east-west is called rough`);
  await page.run(`{ const m = document.getElementById("way"); m.value = "north-south"; m.dispatchEvent(new Event("change", { bubbles: true })); }`);
  await page.shot(`map-${width}`);
  await page.run(`document.getElementById("closer").click(); document.getElementById("closer").click(); document.getElementById("closer").click()`);
  await wait(200);
  await page.shot(`map-close-${width}`);
  const kept = await page.run(TEXT("reading"));
  await page.click(...await spot(answered)); await wait(50); // the zoom was around this place, so it hasn't moved on the screen
  check(kept === await page.run(TEXT("reading")), `${width}: zooming in keeps the chosen place where it was`);
  check(await page.run(`!!document.getElementById("safety").getClientRects().length && ${TEXT("safety")}.includes("Not a safety or engineering tool")`), `${width}: the safety line is there`);
}

const only = process.argv[3];
try {
  for (const [width, height, phone] of [[1280, 860, false], [390, 844, true]]) {
    const page = await firstScreen(width, height, phone);
    if (only !== "first") await theMap(page, width);
    await page.run(`scrollTo(0, 0)`);
    await page.shot(`whole-${width}`, true);
    await page.close();
  }
  slow = process.env.PAGE ? 0 : 4000;
  const patient = await open(390, 844, { phone: true });
  if (await patient.until(`${TEXT("say")} !== ""`, "slow phone: an answer")) {
    const early = JSON.parse(await patient.run(`JSON.stringify({ live: document.getElementById("stage").dataset.live ?? "", say: ${TEXT("say")}, top: document.getElementById("say").getBoundingClientRect().top })`));
    if (slow) check(!early.live && early.say === wanted(patches[0]).say, "slow phone: the saved answer is there before the photos");
    check(early.top < 844, `phone: the answer starts on the first screen, at ${Math.round(early.top)} of 844`);
  }
  slow = 0;
  await patient.run(`document.getElementById("map").scrollIntoView({ block: "center" })`);
  await patient.until(`document.getElementById("map").dataset.ready === "yes"`, "phone: the map loads");
  const r = JSON.parse(await patient.run(`JSON.stringify(document.getElementById("map").getBoundingClientRect())`));
  await patient.pinch(r.left + r.width / 2, r.top + r.height / 2);
  check(await patient.run(`visualViewport.scale === 1 && document.getElementById("map").classList.contains("close")`), "phone: a pinch on the map zooms the map, not the page");
  const without = await open(1280, 860, { before: "delete globalThis.WebAssembly" });
  if (await without.until(`document.getElementById("stage")?.dataset.live === "no"`, "without WebAssembly: a saved result")) {
    check((await without.run(TEXT("status"))).includes("Saved result"), "without WebAssembly: it says the result is saved");
    check((await without.run(TEXT("score-says"))).includes("No scores"), "without WebAssembly: the empty score picture says why");
    check(await without.run(TEXT("say")) === wanted(patches[0]).say, "without WebAssembly: the numbers are still there");
  }
  const file = await open(1280, 860, { url: "file:///" + join(process.cwd(), "build/preview.html").replaceAll("\\", "/") });
  if (await file.until(`document.getElementById("stage")?.dataset.live === "yes"`, "preview file: a live match") && only !== "first") {
    await file.run(`document.getElementById("map").scrollIntoView()`);
    if (await file.until(`document.getElementById("map").dataset.ready === "yes"`, "preview file: the map loads")) check(true, "preview file: works with no server");
  }
  check(!errors.length, `no script errors ${errors[0] ?? ""}`);
  check(!outside.length, `nothing asked of other sites ${outside[0] ?? ""}`);
} finally {
  await new Promise((ok) => { socket.send(JSON.stringify({ id: ++count, method: "Browser.close" })); edge.once("exit", ok); setTimeout(ok, 5000); });
  server.close();
  await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 }).catch(() => {});
}
console.log(failed ? `${failed} FAILED` : "all passed");
process.exit(failed ? 1 : 0);
