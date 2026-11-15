/* Drive docs/index.html through a minimal DOM stub, using only the page's own click handlers. */
const fs = require("fs");
const path = require("path");

function makeEl(tag) {
  const el = {
    tag, children: [], handlers: {}, value: "", className: "", style: { setProperty() {} }, attrs: {}, _text: "",
    scrollTop: 0, scrollHeight: 0, disabled: false, hidden: false, checked: false, max: "0",
    appendChild(c) { this.children.push(c); return c; },
    setAttribute(k, v) { this.attrs[k] = v; },
    addEventListener(ev, fn) { this.handlers[ev] = fn; },
    fire(ev) { if (this.handlers[ev]) this.handlers[ev](); },
    click() { this.fire("click"); },
    select() {},
  };
  Object.defineProperty(el, "textContent", {
    get() { return this._text; },
    set(v) { this._text = v; if (v === "") this.children = []; },
  });
  return el;
}
const byId = {};
const defaults = { size: "5", mode: "pve", side: "0", level: "easy" };
global.AMAZONS_BOT_DELAY = 0;
global.document = {
  documentElement: makeEl("html"),
  getElementById(id) {
    if (!byId[id]) { byId[id] = makeEl("x"); byId[id].value = defaults[id] || ""; }
    return byId[id];
  },
  createElement(tag) { return makeEl(tag); },
};

const html = fs.readFileSync(path.join(__dirname, "..", "docs", "index.html"), "utf8");
const scripts = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
byId["engine-src"] = makeEl("script");
byId["engine-src"]._text = scripts[0];
new Function(scripts[0].replace("const Amazons =", "global.Amazons ="))();
const A = global.Amazons;
new Function("Amazons", scripts[1])(A);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const status = () => byId.status._text;
const squares = () => byId.board.children;
const idx = (sq, size) => (size - 1 - Math.floor(sq / size)) * size + (sq % size);
const clickSq = (sq, size) => squares()[idx(sq, size)].click();

function readBoard(size, turn) {
  const cells = new Uint8Array(size * size);
  squares().forEach((b, i) => {
    const label = b.attrs["aria-label"];
    const r = size - 1 - Math.floor(i / size);
    const sq = r * size + (i % size);
    cells[sq] = /white queen/.test(label) ? 1 : /black queen/.test(label) ? 2 : /burnt/.test(label) ? 3 : 0;
  });
  return new A.Position(size, size, cells, turn);
}
const ended = () => /wins|You win|You lose|resigned/.test(status());
async function settle(max = 400) { for (let i = 0; i < max && /thinking|Looking/.test(status()); i++) await sleep(5); }
function setup(size, mode, side, level = "easy") {
  byId.size.value = String(size); byId.mode.value = mode; byId.side.value = String(side); byId.level.value = level;
  byId.new.click();
}
/* turn of the side to move is derived from how many moves were logged */
const plies = () => (byId.log._text.match(/\d+\. [WB] /g) || []).length;

async function playRandom(size, mode, side) {
  setup(size, mode, side);
  for (let n = 0; n < 300; n++) {
    await settle();
    if (ended()) return;
    const pos = readBoard(size, plies() % 2);
    const ms = A.moves(pos);
    if (!ms.length) throw new Error("no moves but game not ended: " + status());
    const m = ms[Math.floor(Math.random() * ms.length)];
    clickSq(m & 255, size); clickSq((m >> 8) & 255, size); clickSq((m >> 16) & 255, size);
  }
  throw new Error("game did not end");
}

(async () => {
  for (const [size, side] of [[4, 0], [5, 1], [6, 0]]) {
    await playRandom(size, "pve", side);
    console.log(`pve ${size}x${size} human=${side}: ${status()}`);
  }
  await playRandom(4, "pvp", 0);
  if (!/(White|Black) wins/.test(status())) throw new Error("pvp result: " + status());
  console.log("pvp:", status());

  // bot vs bot runs to completion on its own
  setup(4, "eve", 0);
  for (let i = 0; i < 2000 && !ended(); i++) await sleep(5);
  if (!/(White|Black) wins/.test(status())) throw new Error("eve did not finish: " + status());
  console.log("eve:", status());

  // export, reload and compare; review bar
  setup(5, "pvp", 0);
  for (let n = 0; n < 6; n++) {
    const ms = A.moves(readBoard(5, plies() % 2));
    const m = ms[(n * 7) % ms.length];
    clickSq(m & 255, 5); clickSq((m >> 8) & 255, 5); clickSq((m >> 16) & 255, 5);
  }
  const text = byId.moves.value;
  const before = readBoard(5, 0).signature();
  if (plies() !== 6) throw new Error("expected 6 plies, got " + plies());
  byId.new.click();
  byId.moves.value = text;
  byId.load.click();
  if (readBoard(5, 0).signature() !== before || plies() !== 6) throw new Error("load did not restore the game");
  byId.rstart.click();
  if (readBoard(5, 0).signature() !== A.initialPosition(5, 5).signature()) throw new Error("review start wrong");
  byId.rend.click();
  if (readBoard(5, 0).signature() !== before) throw new Error("review end wrong");
  byId.moves.value = "1. a1-a2xa3";
  byId.load.click();
  if (!/Cannot load/.test(status())) throw new Error("illegal import accepted");
  console.log("export/import/review ok");

  // hint, overlay, resign, illegal clicks
  setup(5, "pve", 0, "easy");
  clickSq(12, 5);
  if (!/pick a queen/.test(status())) throw new Error("illegal pick changed state");
  byId.hint.click(); await settle();
  if (!/Hint: [a-e]\d–[a-e]\d×[a-e]\d/.test(status())) throw new Error("hint: " + status());
  byId.overlay.checked = true; byId.overlay.fire("change");
  byId.resign.click();
  if (!/resigned/.test(status())) throw new Error("resign: " + status());
  console.log("ui ok");
})().catch((e) => { console.error(e); process.exit(1); });
