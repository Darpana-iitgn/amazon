/* Parity check: replay Python-generated games and compare move counts and boards. */
const fs = require("fs");
const A = require("./engine.js");

const fixture = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
let checked = 0;
for (const g of fixture) {
  let pos = A.initialPosition(g.w, g.h);
  if (pos.signature() !== g.sig[0]) throw new Error(`start layout differs for ${g.w}x${g.h}`);
  if (Math.abs(A.evaluate(pos) - g.evals[0]) > 1e-9) throw new Error(`start evaluation differs for ${g.w}x${g.h}`);
  for (let i = 0; i < g.moves.length; i++) {
    const ms = A.moves(pos);
    if (ms.length !== g.counts[i]) throw new Error(`${g.w}x${g.h} ply ${i}: ${ms.length} vs ${g.counts[i]}`);
    const m = g.moves[i];
    if (!ms.includes(m) || !A.isLegal(pos, m)) throw new Error(`move ${m} not legal at ply ${i}`);
    if (A.moveToString(m, g.w) !== g.names[i]) throw new Error(`notation differs: ${A.moveToString(m, g.w)} vs ${g.names[i]}`);
    if (A.parseMove(g.names[i], g.w, g.h) !== m) throw new Error(`parse differs for ${g.names[i]}`);
    pos = A.apply(pos, m);
    const ev = A.evaluate(pos);
    if (Math.abs(ev - g.evals[i + 1]) > 1e-9 * Math.max(1, Math.abs(ev))) throw new Error(`evaluation differs at ply ${i}: ${ev} vs ${g.evals[i + 1]}`);
    if (pos.signature() !== g.sig[i + 1]) throw new Error(`board differs after ply ${i}`);
    checked++;
  }
  if (A.hasMove(pos) !== g.has_move_end) throw new Error("terminal status differs");
}
// the bot must always return a legal move
const p = A.initialPosition(6, 6);
const mv = A.bestMove(p, 2, 4, () => 0.5);
if (!A.isLegal(p, mv)) throw new Error("bot returned illegal move");
const t = A.bestMoveTimed(A.initialPosition(6, 6), 150, 4, () => 0.5, 4);
if (!A.isLegal(A.initialPosition(6, 6), t)) throw new Error("timed bot returned illegal move");
const terr = A.territory(A.initialPosition(5, 5));
if (terr.length !== 25) throw new Error("territory size");
console.log(`ok: ${checked} plies checked`);
