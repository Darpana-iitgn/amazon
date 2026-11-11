"""Compiled exhaustive solver for small boards (up to 31 cells).

Positions are stored relative to the side to move: bit codes per cell are
0 empty, 1 mover queen, 2 opponent queen, 3 arrow (2 bits per cell, packed in
an int64). The canonical key is the minimum over the board symmetries, so the
transposition table needs no colour or turn bit. The search is iterative (no
recursion) and returns whether the side to move wins under normal play.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import numpy as np
from numba import njit

from amazons.board import Position
from amazons.symmetry import _transforms

log = logging.getLogger("amazons.fastsolve")

MAX_PLY = 40
MAX_MOVES = 1024
BUCKET = 4

_M1 = 0x5555555555555555
_M2 = 0x3333333333333333
_M4 = 0x0F0F0F0F0F0F0F0F


@njit(cache=True, inline="always")
def popcount(x: int) -> int:
    x = x - ((x >> 1) & _M1)
    x = (x & _M2) + ((x >> 2) & _M2)
    x = (x + (x >> 4)) & _M4
    return ((x * 0x0101010101010101) >> 56) & 0xFF


@njit(cache=True, inline="always")
def spread(x: int) -> int:
    """Place bit i of x at bit 2i."""
    x &= 0xFFFFFFFF
    x = (x | (x << 16)) & 0x0000FFFF0000FFFF
    x = (x | (x << 8)) & 0x00FF00FF00FF00FF
    x = (x | (x << 4)) & _M4
    x = (x | (x << 2)) & _M2
    x = (x | (x << 1)) & _M1
    return x


@njit(cache=True)
def reach(step: np.ndarray, sq: int, occ: int) -> int:
    """Bitmask of squares reachable by sliding from sq."""
    out = 0
    for d in range(8):
        s = step[d, sq]
        while s >= 0 and ((occ >> s) & 1) == 0:
            out |= 1 << s
            s = step[d, s]
    return out


@njit(cache=True)
def canonical(
    me: int, opp: int, arr: int, perm: np.ndarray, nsym: int, nchunk: int
) -> int:
    key = spread(me) | (spread(opp) << 1) | (spread(arr) * 3)
    best = key
    for t in range(1, nsym):
        k = 0
        x = key
        for c in range(nchunk):
            k |= perm[t, c, x & 0xFF]
            x >>= 8
        best = min(best, k)
    return best


@njit(cache=True)
def tt_probe(tt: np.ndarray, key: int, mask: int) -> int:
    """Return 1 (mover wins), 0 (mover loses) or -1 (unknown)."""
    tag = (key + 1) << 1
    base = ((key * 0x9E3779B97F4A7C15) >> 24) & mask
    for i in range(BUCKET):
        e = tt[(base + i) & mask]
        if (e & ~1) == tag and e != 0:
            return e & 1
    return -1


@njit(cache=True)
def tt_store(tt: np.ndarray, key: int, res: int, mask: int) -> int:
    """Store a result; return 1 if an unrelated entry was overwritten."""
    tag = ((key + 1) << 1) | res
    base = ((key * 0x9E3779B97F4A7C15) >> 24) & mask
    for i in range(BUCKET):
        j = (base + i) & mask
        if tt[j] == 0 or (tt[j] & ~1) == (tag & ~1):
            tt[j] = tag
            return 0
    tt[(base + (key & (BUCKET - 1))) & mask] = tag
    return 1


@njit(cache=True)
def neighbours(s: int, consts: np.ndarray) -> int:
    """Squares 8-adjacent to any square in mask s (not masked to the board)."""
    w = consts[0]
    not0 = consts[1]
    notl = consts[2]
    return (
        ((s << 1) & not0)
        | ((s >> 1) & notl)
        | (s << w)
        | (s >> w)
        | ((s << (w + 1)) & not0)
        | ((s << (w - 1)) & notl)
        | ((s >> (w - 1)) & not0)
        | ((s >> (w + 1)) & notl)
    ) & consts[3]


@njit(cache=True)
def plod(queens: int, free: int, consts: np.ndarray) -> int:
    """Guaranteed move count for queens alone in a territory.

    Each queen repeatedly steps to an adjacent free square and shoots back at
    the square it left (Warnsdorff choice). Every step is legal, so the count
    is a lower bound on the territory value.
    """
    total = 0
    q = queens
    while q:
        low = q & -q
        q ^= low
        cur = low
        while True:
            cand = neighbours(cur, consts) & free
            if not cand:
                break
            best = 0
            best_deg = 99
            c = cand
            while c:
                cl = c & -c
                c ^= cl
                deg = popcount(neighbours(cl, consts) & free)
                if deg < best_deg:
                    best_deg = deg
                    best = cl
            free ^= best
            total += 1
            cur = best
    return total


@njit(cache=True)
def static_bounds(me: int, opp: int, arr: int, consts: np.ndarray) -> int:
    """Decide the position from region bounds: 1 mover wins, 0 mover loses, -1 unknown.

    diff = (moves mover can make) - (moves opponent can make). Territories give
    exact integers in [plod, empties]; contested regions give [-empties, empties].
    The mover wins if diff >= 1 is guaranteed and loses if diff <= 0 is guaranteed.
    """
    full = consts[3]
    alive = full & ~arr
    remaining = alive
    lo = 0
    hi = 0
    while remaining:
        comp = remaining & -remaining
        while True:
            grown = (comp | neighbours(comp, consts)) & alive
            if grown == comp:
                break
            comp = grown
        remaining ^= comp
        qm = comp & me
        qo = comp & opp
        v = popcount(comp & ~(me | opp))
        if v == 0:
            continue
        if qm and not qo:
            lo += plod(qm, comp & ~(me | opp), consts)
            hi += v
        elif qo and not qm:
            lo -= v
            hi -= plod(qo, comp & ~(me | opp), consts)
        elif qm and qo:
            lo -= v
            hi += v
    if lo >= 1:
        return 1
    if hi <= 0:
        return 0
    return -1


@njit(cache=True)
def normalize(me: int, opp: int, arr: int, consts: np.ndarray) -> int:
    """Return arrows with provably dead squares burnt.

    Trapped queens (every neighbour burnt) can never move and block exactly
    like arrows. Squares not connected to any live queen can never be used.
    Both changes leave the game unchanged but merge transposed positions.
    """
    full = consts[3]
    q = me | opp
    # permanently trapped queens act as arrows
    changed = True
    while changed:
        changed = False
        open_sq = full & ~arr  # squares that are not burnt (queens may move away)
        qq = q & ~arr
        while qq:
            low = qq & -qq
            qq ^= low
            if not (neighbours(low, consts) & open_sq):
                arr |= low
                changed = True
    live = q & ~arr
    me &= ~arr
    opp &= ~arr
    alive = full & ~arr
    comp = live
    while True:
        grown = (comp | neighbours(comp, consts)) & alive
        if grown == comp:
            break
        comp = grown
    return arr | (alive & ~comp)


@njit(cache=True)
def gen_moves(
    step: np.ndarray,
    me: int,
    opp: int,
    arr: int,
    mv: np.ndarray,
    sc: np.ndarray,
    score: bool,
) -> int:
    """Fill mv (packed from|to<<8|arrow<<16) and sc (ordering score). Return count."""
    occ = me | opp | arr
    n = 0
    q = me
    while q:
        low = q & -q
        frm = popcount(low - 1)
        q ^= low
        tos = reach(step, frm, occ)
        while tos:
            tl = tos & -tos
            to = popcount(tl - 1)
            tos ^= tl
            occ2 = (occ ^ low) | tl
            ars = reach(step, to, occ2)
            while ars:
                al = ars & -ars
                ar = popcount(al - 1)
                ars ^= al
                mv[n] = frm | (to << 8) | (ar << 16)
                if score:
                    # fewer opponent moves and more own moves is better
                    occ3 = occ2 | al
                    nme = (me ^ low) | tl
                    om = 0
                    oq = opp
                    while oq:
                        ol = oq & -oq
                        oq ^= ol
                        om += popcount(reach(step, popcount(ol - 1), occ3))
                    mm = 0
                    mq = nme
                    while mq:
                        ml = mq & -mq
                        mq ^= ml
                        mm += popcount(reach(step, popcount(ml - 1), occ3))
                    sc[n] = om * 2 - mm
                else:
                    sc[n] = 0
                n += 1
    return n


@njit(cache=True)
def search(
    me0: int,
    opp0: int,
    arr0: int,
    step: np.ndarray,
    perm: np.ndarray,
    nsym: int,
    nchunk: int,
    tt: np.ndarray,
    node_limit: int,
    order_ply: int,
    stats: np.ndarray,
    root_move: np.ndarray,
    consts: np.ndarray,
    bound_arrows: int,
    min_work: int,
    normalise: bool,
) -> int:
    """Return 1 if mover wins, 0 if loses, -1 if node_limit hit.

    stats: [nodes, tt_hits, overwrites, stored, bound_cutoffs]. root_move[0] gets a winning move.
    """
    mask = tt.shape[0] - 1
    P_ME = np.zeros(MAX_PLY, np.int64)
    P_OPP = np.zeros(MAX_PLY, np.int64)
    P_ARR = np.zeros(MAX_PLY, np.int64)
    P_KEY = np.zeros(MAX_PLY, np.int64)
    P_N = np.zeros(MAX_PLY, np.int64)
    P_I = np.zeros(MAX_PLY, np.int64)
    P_CUR = np.zeros(MAX_PLY, np.int64)
    P_START = np.zeros(MAX_PLY, np.int64)
    MV = np.zeros((MAX_PLY, MAX_MOVES), np.int64)
    SC = np.zeros((MAX_PLY, MAX_MOVES), np.int64)

    p = 0
    P_ME[0] = me0
    P_OPP[0] = opp0
    P_ARR[0] = arr0
    need_init = True
    while True:
        res = -1
        from_tt = False
        if need_init:
            if normalise:
                a2 = normalize(P_ME[p], P_OPP[p], P_ARR[p], consts)
                P_ARR[p] = a2
                P_ME[p] &= ~a2
                P_OPP[p] &= ~a2
            key = canonical(P_ME[p], P_OPP[p], P_ARR[p], perm, nsym, nchunk)
            P_KEY[p] = key
            r = tt_probe(tt, key, mask)
            if r >= 0:
                stats[1] += 1
                res = r
                from_tt = True
            else:
                stats[0] += 1
                P_START[p] = stats[0]
                if stats[0] >= node_limit:
                    return -1
                if bound_arrows >= 0 and popcount(P_ARR[p]) >= bound_arrows:
                    b = static_bounds(P_ME[p], P_OPP[p], P_ARR[p], consts)
                    if b >= 0:
                        res = b
                        stats[4] += 1
            if res < 0 and not from_tt:
                n = gen_moves(
                    step, P_ME[p], P_OPP[p], P_ARR[p], MV[p], SC[p], p < order_ply
                )
                P_N[p] = n
                P_I[p] = 0
                if n == 0:
                    res = 0
            need_init = False
        if res < 0:
            i = P_I[p]
            if i >= P_N[p]:
                res = 0  # every reply wins for the opponent
            else:
                if p < order_ply:
                    b = i
                    for j in range(i + 1, P_N[p]):
                        if SC[p, j] < SC[p, b]:
                            b = j
                    tmp = MV[p, i]
                    MV[p, i] = MV[p, b]
                    MV[p, b] = tmp
                    tmp = SC[p, i]
                    SC[p, i] = SC[p, b]
                    SC[p, b] = tmp
                m = MV[p, i]
                P_I[p] = i + 1
                P_CUR[p] = m
                if p == 0:
                    stats[5] = i + 1
                frm = m & 0xFF
                to = (m >> 8) & 0xFF
                ar = (m >> 16) & 0xFF
                nme = (P_ME[p] ^ (1 << frm)) | (1 << to)
                P_ME[p + 1] = P_OPP[p]
                P_OPP[p + 1] = nme
                P_ARR[p + 1] = P_ARR[p] | (1 << ar)
                p += 1
                need_init = True
                continue
        # a result is known for the node at ply p: propagate upward
        while True:
            if not from_tt and stats[0] - P_START[p] >= min_work:
                stats[2] += tt_store(tt, P_KEY[p], res, mask)
                stats[3] += 1
            from_tt = False
            if p == 0:
                return res
            p -= 1
            if res == 0:
                # the child loses, so this node wins with the move just played
                res = 1
                if p == 0:
                    root_move[0] = P_CUR[0]
            else:
                break


@dataclass
class FastSolver:
    """Wraps the compiled search for one board size."""

    width: int
    height: int
    tt_bits: int = 24

    def __post_init__(self) -> None:
        cells = self.width * self.height
        if cells > 31:
            raise ValueError("fast solver supports at most 31 cells")
        self.step = self._build_step()
        self.perm, self.nsym, self.nchunk = self._build_perm()
        self.tt = np.zeros(1 << self.tt_bits, np.int64)
        self.stats = np.zeros(6, np.int64)
        self.consts = self._build_consts()
        self.root_moves = 0

    def _build_step(self) -> np.ndarray:
        w, h = self.width, self.height
        dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
        step = np.full((8, w * h), -1, np.int64)
        for d, (dr, dc) in enumerate(dirs):
            for sq in range(w * h):
                r, c = divmod(sq, w)
                r += dr
                c += dc
                if 0 <= r < h and 0 <= c < w:
                    step[d, sq] = r * w + c
        return step

    def _build_consts(self) -> np.ndarray:
        """[width, mask without column 0, mask without last column, full mask]."""
        w, h = self.width, self.height
        col0 = sum(1 << (r * w) for r in range(h))
        last = sum(1 << (r * w + w - 1) for r in range(h))
        full = (1 << (w * h)) - 1
        return np.array([w, full & ~col0, full & ~last, full], np.int64)

    def _build_perm(self) -> tuple[np.ndarray, int, int]:
        """perm[t, chunk, byte]: packed key chunk under symmetry t."""
        maps = _transforms(self.width, self.height)
        cells = self.width * self.height
        nchunk = (2 * cells + 7) // 8
        perm = np.zeros((len(maps), nchunk, 256), np.int64)
        for t, m in enumerate(maps):
            for c in range(nchunk):
                for byte in range(256):
                    out = 0
                    for i in range(4):
                        sq = c * 4 + i
                        code = (byte >> (2 * i)) & 3
                        if code and sq < cells:
                            out |= code << (2 * m[sq])
                    perm[t, c, byte] = out
        return perm, len(maps), nchunk

    def solve(
        self,
        pos: Position,
        node_limit: int = 1 << 62,
        order_ply: int = 6,
        bound_arrows: int = -1,
        min_work: int = 1,
        normalise: bool = True,
    ) -> tuple[int, int | None]:
        """Return (result, winning root move packed or None). result: 1 win, 0 loss, -1 unknown."""
        me, opp = (pos.white, pos.black) if pos.turn == 0 else (pos.black, pos.white)
        root = np.zeros(1, np.int64)
        self.root_moves = pos.count_moves()
        t0 = time.time()
        res = int(
            search(
                me,
                opp,
                pos.arrows,
                self.step,
                self.perm,
                self.nsym,
                self.nchunk,
                self.tt,
                node_limit,
                order_ply,
                self.stats,
                root,
                self.consts,
                bound_arrows,
                min_work,
                normalise,
            )
        )
        log.info(
            "result=%d nodes=%d tt_hits=%d overwrites=%d stored=%d bound_cutoffs=%d root_move=%d/%d time=%.1fs",
            res,
            self.stats[0],
            self.stats[1],
            self.stats[2],
            self.stats[3],
            self.stats[4],
            self.stats[5],
            self.root_moves,
            time.time() - t0,
        )
        return res, (int(root[0]) if res == 1 else None)
