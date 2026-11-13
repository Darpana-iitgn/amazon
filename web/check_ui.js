/* Drive docs/index.html through a minimal DOM stub: play games using only click handlers. */
const fs = require("fs");
const path = require("path");

function makeEl(tag) {
  const el = {
    tag, children: [], handlers: {}, value: "", className: "", style: {}, attrs: {}, _text: "", scrollTop: 0, scrollHeight: 0, disabled: false,
    appendChild(c) { this.children.push(c); return c; },
    setAttribute(k, v) { this.attrs[k] = v; },
    addEventListener(ev, fn) { this.handlers[ev] = fn; },
    click() { if (this.handlers.click) this.handlers.click(); },
  };
  Object.defineProperty(el, "textContent", {
    get() { return this._text; },
    set(v) { this._text = v; if (v === "") this.children = []; },
  });
  return el;
}
const byId = {};
const defaults = { size: "5", side: "0", level: "easy" };
global.document = {
  getElementById(id) { if (!byId[id]) { byId[id] = makeEl("x"); byId[id].value = defaults[id] || ""; } return byId[id]; },
  createElement(tag) { return makeEl(tag); },
};

const html = fs.readFileSync(path.join(__dirname, "..", "docs", "index.html"), "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
const engineSrc = scripts[0].replace("const Amazons =", "global.Amazons =");
new Function(engineSrc)();
const A = global.Amazons;
new Function("Amazons", scripts[1])(A);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const status = () => byId.status._text;
const squares = () => byId.board.children;
const sqIndex = (i, size) => { const r = size - 1 - Math.floor(i / size); return r * size + (i % size); };
function clickSq(sq, size) { squares()[(size - 1 - Math.floor(sq / size)) * size + (sq % size)].click(); }

async function playGame(size, side, level) {
  byId.size.value = String(size); byId.side.value = String(side); byId.level.value = level;
  byId.new.click();
  let turns = 0;
  for (;;) {
    for (let i = 0; i < 200 && /thinking/.test(status()); i++) await sleep(10);
    if (/You (win|lose)/.test(status())) return status();
    if (++turns > 200) throw new Error("game did not end");
    // reconstruct the position from the rendered board and pick a random legal move via clicks
    const cells = new Uint8Array(size * size);
    squares().forEach((b, i) => {
      const label = b.attrs["aria-label"];
      cells[sqIndex(i, size)] = /white queen/.test(label) ? 1 : /black queen/.test(label) ? 2 : /burnt/.test(label) ? 3 : 0;
    });
    const pos = new A.Position(size, size, cells, side);
    const ms = A.moves(pos);
    if (!ms.length) throw new Error("UI shows no end but no moves: " + status());
    const m = ms[Math.floor(Math.random() * ms.length)];
    clickSq(m & 255, size); clickSq((m >> 8) & 255, size); clickSq((m >> 16) & 255, size);
  }
}

(async () => {
  for (const [size, side] of [[4, 0], [5, 1], [6, 0]]) {
    const result = await playGame(size, side, "easy");
    console.log(`${size}x${size} human=${side}: ${result}`);
  }
  // illegal clicks must be ignored
  byId.size.value = "5"; byId.side.value = "0"; byId.new.click();
  clickSq(12, 5); // empty centre square: no effect
  if (!/pick a queen/.test(status())) throw new Error("illegal pick changed state");
  console.log("ui ok");
})().catch((e) => { console.error(e); process.exit(1); });
