/* Game of the Amazons: rules engine, evaluation and alpha-beta bot.
 * Mirrors src/amazons/board.py (rules, start layouts) and a subset of
 * src/amazons/bot (queen/king distance territory, guard term, phase weights).
 * Cells: 0 empty, 1 white queen, 2 black queen, 3 arrow. Row 0 is the bottom rank.
 */
const Amazons = (() => {
  const DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
  const WHITE = 0;
  const BLACK = 1;
  const QUEEN = [1, 2]; // cell value of each side's queens
  const ARROW = 3;

  class Position {
    constructor(w, h, cells, turn) {
      this.w = w;
      this.h = h;
      this.cells = cells;
      this.turn = turn;
    }
    clone() {
      return new Position(this.w, this.h, this.cells.slice(), this.turn);
    }
    signature() {
      return Array.from(this.cells).join("");
    }
  }

  function initialPosition(w, h) {
    const cells = new Uint8Array(w * h);
    const put = (r, c, v) => { cells[r * w + c] = v; };
    if (w === 10 && h === 10) {
      [[3, 0], [0, 3], [0, 6], [3, 9]].forEach(([r, c]) => put(r, c, 1));
      [[6, 0], [9, 3], [9, 6], [6, 9]].forEach(([r, c]) => put(r, c, 2));
    } else {
      const corners = [[0, 0, 1, 1], [0, w - 1, 1, -1], [h - 1, 0, -1, 1], [h - 1, w - 1, -1, -1]];
      corners.forEach(([row, col, dr, dc], i) => {
        const v = i < 2 ? 1 : 2;
        put(row, col + dc, v);
        put(row + dr, col, v);
      });
    }
    return new Position(w, h, cells, WHITE);
  }

  /* Squares reachable by sliding from sq; the square `vacated` counts as empty. */
  function slide(pos, sq, vacated) {
    const { w, h, cells } = pos;
    const out = [];
    const r0 = Math.floor(sq / w);
    const c0 = sq % w;
    for (const [dr, dc] of DIRS) {
      let r = r0 + dr;
      let c = c0 + dc;
      while (r >= 0 && r < h && c >= 0 && c < w) {
        const s = r * w + c;
        if (cells[s] !== 0 && s !== vacated) break;
        out.push(s);
        r += dr;
        c += dc;
      }
    }
    return out;
  }

  function queenSquares(pos, side) {
    const out = [];
    for (let i = 0; i < pos.cells.length; i++) if (pos.cells[i] === QUEEN[side]) out.push(i);
    return out;
  }

  /* Legal moves for the side to move, packed as from | to << 8 | arrow << 16. */
  function moves(pos) {
    const out = [];
    const q = QUEEN[pos.turn];
    for (const from of queenSquares(pos, pos.turn)) {
      for (const to of slide(pos, from, -1)) {
        pos.cells[from] = 0;
        pos.cells[to] = q;
        for (const arrow of slide(pos, to, -1)) out.push(from | (to << 8) | (arrow << 16));
        pos.cells[to] = 0;
        pos.cells[from] = q;
      }
    }
    return out;
  }

  function hasMove(pos) {
    for (const from of queenSquares(pos, pos.turn)) if (slide(pos, from, -1).length) return true;
    return false;
  }

  function apply(pos, m) {
    const from = m & 255;
    const to = (m >> 8) & 255;
    const arrow = (m >> 16) & 255;
    const next = pos.clone();
    next.cells[from] = 0;
    next.cells[to] = QUEEN[pos.turn];
    next.cells[arrow] = ARROW;
    next.turn = 1 - pos.turn;
    return next;
  }

  /* Destinations for one queen, and arrow targets after a queen move (for the UI). */
  function queenTargets(pos, from) {
    return slide(pos, from, -1);
  }
  function arrowTargets(pos, from, to) {
    const t = pos.clone();
    t.cells[from] = 0;
    t.cells[to] = QUEEN[pos.turn];
    return slide(t, to, -1);
  }

  function isLegal(pos, m) {
    const from = m & 255;
    const to = (m >> 8) & 255;
    const arrow = (m >> 16) & 255;
    if (pos.cells[from] !== QUEEN[pos.turn]) return false;
    if (!queenTargets(pos, from).includes(to)) return false;
    return arrowTargets(pos, from, to).includes(arrow);
  }

  /* ---- evaluation: positive favours White ---- */

  function queenDistances(pos, side) {
    const { w, h, cells } = pos;
    const n = w * h;
    const dist = new Int16Array(n).fill(99);
    let frontier = queenSquares(pos, side);
    frontier.forEach((s) => { dist[s] = 0; });
    let d = 0;
    while (frontier.length) {
      d++;
      const next = [];
      for (const sq of frontier) {
        const r0 = Math.floor(sq / w);
        const c0 = sq % w;
        for (const [dr, dc] of DIRS) {
          let r = r0 + dr;
          let c = c0 + dc;
          while (r >= 0 && r < h && c >= 0 && c < w) {
            const s = r * w + c;
            if (cells[s] === ARROW) break; // queens do not block distance
            if (dist[s] === 99) { dist[s] = d; next.push(s); }
            r += dr;
            c += dc;
          }
        }
      }
      frontier = next;
    }
    return dist;
  }

  function kingDistances(pos, side) {
    const { w, h, cells } = pos;
    const dist = new Int16Array(w * h).fill(99);
    let frontier = queenSquares(pos, side);
    frontier.forEach((s) => { dist[s] = 0; });
    let d = 0;
    while (frontier.length) {
      d++;
      const next = [];
      for (const sq of frontier) {
        const r0 = Math.floor(sq / w);
        const c0 = sq % w;
        for (const [dr, dc] of DIRS) {
          const r = r0 + dr;
          const c = c0 + dc;
          if (r < 0 || r >= h || c < 0 || c >= w) continue;
          const s = r * w + c;
          if (cells[s] !== ARROW && dist[s] === 99) { dist[s] = d; next.push(s); }
        }
      }
      frontier = next;
    }
    return dist;
  }

  function evaluate(pos) {
    const n = pos.w * pos.h;
    let arrows = 0;
    for (let i = 0; i < n; i++) if (pos.cells[i] === ARROW) arrows++;
    const phase = arrows / n;
    const tempo = pos.turn === WHITE ? 0.25 : -0.25;
    const qw = queenDistances(pos, WHITE);
    const qb = queenDistances(pos, BLACK);
    const kw = kingDistances(pos, WHITE);
    const kb = kingDistances(pos, BLACK);
    let t1 = 0, c1 = 0, t2 = 0, c2 = 0, guard = 0;
    for (let s = 0; s < n; s++) {
      if (pos.cells[s] !== 0) continue;
      const a = qw[s], b = qb[s];
      t1 += a < b ? 1 : b < a ? -1 : tempo;
      c1 += Math.pow(2, -a) - Math.pow(2, -b);
      const ka = kw[s], kb2 = kb[s];
      t2 += ka < kb2 ? 1 : kb2 < ka ? -1 : tempo;
      c2 += Math.max(-1, Math.min(1, (kb2 - ka) / 6));
      guard += (a === 1 && b > 1 ? 1 : 0) - (b === 1 && a > 1 ? 1 : 0);
    }
    const early = 1 - 0.7 * phase;
    const late = 0.1 + 0.9 * phase;
    return late * (t1 + t2) + early * (2 * c1 + c2) + 0.15 * guard;
  }

  /* ---- search ---- */

  const WIN = 1e6;

  function staticFor(pos) {
    const v = evaluate(pos);
    return pos.turn === WHITE ? v : -v;
  }

  function ordered(pos, k, rng) {
    const ms = moves(pos);
    if (k === null || ms.length <= k) return ms;
    const scored = ms.map((m) => [-staticFor(apply(pos, m)) + rng() * 1e-6, m]);
    scored.sort((x, y) => y[0] - x[0]);
    return scored.slice(0, k).map((x) => x[1]);
  }

  function negamax(pos, depth, alpha, beta, ply, k, rng) {
    if (!hasMove(pos)) return -WIN + ply;
    if (depth === 0) return staticFor(pos);
    let best = -Infinity;
    for (const m of ordered(pos, k, rng)) {
      const v = -negamax(apply(pos, m), depth - 1, -beta, -alpha, ply + 1, k, rng);
      if (v > best) best = v;
      if (v > alpha) alpha = v;
      if (alpha >= beta) break;
    }
    return best;
  }

  function bestMove(pos, depth, k, rng = Math.random) {
    const cand = ordered(pos, k, rng);
    let best = cand[0];
    let bestV = -Infinity;
    let alpha = -Infinity;
    for (const m of cand) {
      const v = -negamax(apply(pos, m), depth - 1, -Infinity, -alpha, 1, k, rng);
      if (v > bestV) { bestV = v; best = m; }
      if (v > alpha) alpha = v;
    }
    return best;
  }


  /* ---- notation: "d1-d4xd7" (file letter + rank from the bottom) ---- */

  function squareName(sq, w) {
    return String.fromCharCode(97 + (sq % w)) + (Math.floor(sq / w) + 1);
  }
  function moveToString(m, w) {
    return `${squareName(m & 255, w)}-${squareName((m >> 8) & 255, w)}x${squareName((m >> 16) & 255, w)}`;
  }
  function parseSquare(txt, w, h) {
    const mt = /^([a-z])(\d{1,2})$/.exec(txt);
    if (!mt) return -1;
    const c = mt[1].charCodeAt(0) - 97;
    const r = parseInt(mt[2], 10) - 1;
    return c >= 0 && c < w && r >= 0 && r < h ? r * w + c : -1;
  }
  /* Parse "d1-d4xd7" (also accepts en dash and the multiplication sign). Returns -1 if malformed. */
  function parseMove(txt, w, h) {
    const mt = /^\s*([a-z]\d{1,2})\s*[-\u2013]\s*([a-z]\d{1,2})\s*[x\u00d7]\s*([a-z]\d{1,2})\s*$/i.exec(txt);
    if (!mt) return -1;
    const [a, b, c] = [1, 2, 3].map((i) => parseSquare(mt[i].toLowerCase(), w, h));
    return a < 0 || b < 0 || c < 0 ? -1 : a | (b << 8) | (c << 16);
  }

  /* +1 where White reaches the square first by queen moves, -1 for Black, 0 for ties/unreachable. */
  function territory(pos) {
    const qw = queenDistances(pos, WHITE);
    const qb = queenDistances(pos, BLACK);
    const out = new Int8Array(pos.w * pos.h);
    for (let s = 0; s < out.length; s++) {
      if (pos.cells[s] !== 0) continue;
      out[s] = qw[s] < qb[s] ? 1 : qb[s] < qw[s] ? -1 : 0;
    }
    return out;
  }

  /* ---- timed iterative deepening ---- */

  class Timeout extends Error {}
  let deadline = Infinity;

  function negamaxT(pos, depth, alpha, beta, ply, k, rng) {
    if (Date.now() > deadline) throw new Timeout();
    if (!hasMove(pos)) return -WIN + ply;
    if (depth === 0) return staticFor(pos);
    let best = -Infinity;
    for (const m of ordered(pos, k, rng)) {
      const v = -negamaxT(apply(pos, m), depth - 1, -beta, -alpha, ply + 1, k, rng);
      if (v > best) best = v;
      if (v > alpha) alpha = v;
      if (alpha >= beta) break;
    }
    return best;
  }

  /* Best move within roughly `ms` milliseconds; always completes depth 1. */
  function bestMoveTimed(pos, ms, k, rng = Math.random, maxDepth = 6) {
    let cand = ordered(pos, k, rng);
    let best = cand[0];
    deadline = Infinity;
    for (let depth = 1; depth <= maxDepth; depth++) {
      if (depth === 2) deadline = Date.now() + ms;
      let roundBest = cand[0];
      let roundV = -Infinity;
      let alpha = -Infinity;
      const scored = [];
      try {
        for (const m of cand) {
          const v = -negamaxT(apply(pos, m), depth - 1, -Infinity, -alpha, 1, k, rng);
          scored.push([v, m]);
          if (v > roundV) { roundV = v; roundBest = m; }
          if (v > alpha) alpha = v;
        }
      } catch (e) {
        if (e instanceof Timeout) break;
        throw e;
      }
      best = roundBest;
      if (roundV > WIN / 2) break; // forced win found
      scored.sort((x, y) => y[0] - x[0]);
      cand = scored.map((x) => x[1]);
    }
    deadline = Infinity;
    return best;
  }

  const LEVELS = {
    easy: { ms: 0, depth: 1, k: 1 },
    medium: { ms: 700, depth: 2, k: 6 },
    hard: { ms: 3000, depth: 6, k: 6 },
  };

  /* Move for a named level (timed search for medium and hard). */
  function levelMove(pos, level, rng = Math.random) {
    const cfg = LEVELS[level];
    return cfg.ms === 0 ? bestMove(pos, cfg.depth, cfg.k, rng) : bestMoveTimed(pos, cfg.ms, cfg.k, rng, cfg.depth);
  }

  return {
    WHITE, BLACK, ARROW, Position, initialPosition, moves, hasMove, apply, isLegal,
    queenTargets, arrowTargets, queenSquares, evaluate, bestMove, bestMoveTimed, levelMove, LEVELS,
    squareName, moveToString, parseMove, territory,
  };
})();

if (typeof module !== "undefined") module.exports = Amazons;
