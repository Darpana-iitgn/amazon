/* Parity check: replay Python-generated games and compare move counts and boards. */
const fs = require("fs");
const A = require("./engine.js");

const fixture = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
let checked = 0;
for (const g of fixture) {
  let pos = A.initialPosition(g.w, g.h);
  if (pos.signature() !== g.sig[0]) throw new Error(`start layout differs for ${g.w}x${g.h}`);
  for (let i = 0; i < g.moves.length; i++) {
    const ms = A.moves(pos);
    if (ms.length !== g.counts[i]) throw new Error(`${g.w}x${g.h} ply ${i}: ${ms.length} vs ${g.counts[i]}`);
    const m = g.moves[i];
    if (!ms.includes(m) || !A.isLegal(pos, m)) throw new Error(`move ${m} not legal at ply ${i}`);
    pos = A.apply(pos, m);
    if (pos.signature() !== g.sig[i + 1]) throw new Error(`board differs after ply ${i}`);
    checked++;
  }
  if (A.hasMove(pos) !== g.has_move_end) throw new Error("terminal status differs");
}
// the bot must always return a legal move
const p = A.initialPosition(6, 6);
const mv = A.bestMove(p, 2, 4, () => 0.5);
if (!A.isLegal(p, mv)) throw new Error("bot returned illegal move");
console.log(`ok: ${checked} plies checked`);
