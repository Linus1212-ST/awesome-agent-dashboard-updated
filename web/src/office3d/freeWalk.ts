// Sessions with no plan in the town (the owner, 2026-12-19: "the office view and galaxy view not having free style session,
// Add a way to display them"; picked "C. Walkers in the street, ships in space", note "when done it come to option A", read
// as "1. A session that ends goes to the hall"; "B. Last 24 hours"). A session at work walks the town's sidewalks, round the
// block between two avenues; when it ends it walks on to the east road and into the Free work hall (free_hall.py).
// Streets from city_v3.py: inner walk 4.80 to 4.95, outer walk 15.40 to 15.55, avenue walks 0.48 off each avenue's middle
// (road 0.8, walk 1.12), avenues 20 degrees before each house (engine coords), the east road's walk at y = 0.48.
export type P2 = [number, number];
export type FreeSess = { id: string; t: string; live: boolean; lastAt: string };
export type Hall = { x: number; y: number; door: P2; gate: P2; lot: number };
export type Walker = { id: string; loop: Path; s: number; sp: number; rev: boolean; walked: number; look: number; lane: number;
  exit: Path | null; e: number; gone: boolean; x: number; y: number; face: number };
type Path = { p: P2[]; cum: number[]; outer: boolean[]; closed: boolean };

export const WALK = { inner: 4.875, outer: 15.475, side: 0.48, speed: 0.24 };
const STEP = 0.15;

const hash = (s: string) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; };
const pathOf = (p: P2[], outer: boolean[], closed: boolean): Path => {
  const cum = [0]; const n = closed ? p.length : p.length - 1;
  for (let i = 0; i < n; i++) { const a = p[i], b = p[(i + 1) % p.length]; cum.push(cum[i] + Math.hypot(b[0] - a[0], b[1] - a[1])); }
  return { p, cum, outer, closed };
};
const len = (q: Path) => q.cum[q.cum.length - 1];
/** the point and heading at arc length s on a path */
export function at(q: Path, s: number): { x: number; y: number; face: number; i: number } {
  const L = len(q); s = q.closed ? ((s % L) + L) % L : Math.max(0, Math.min(L, s));
  let lo = 0, hi = q.cum.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (q.cum[m] <= s) lo = m; else hi = m; }
  const a = q.p[lo], b = q.p[(lo + 1) % q.p.length], seg = q.cum[lo + 1] - q.cum[lo] || 1, u = (s - q.cum[lo]) / seg;
  return { x: a[0] + (b[0] - a[0]) * u, y: a[1] + (b[1] - a[1]) * u, face: Math.atan2(b[1] - a[1], b[0] - a[0]), i: lo };
}
const arc = (r: number, a0: number, a1: number): P2[] => { const n = Math.max(1, Math.ceil(Math.abs(a1 - a0) * r / STEP)), out: P2[] = [];
  for (let k = 0; k <= n; k++) { const a = a0 + (a1 - a0) * k / n; out.push([r * Math.cos(a), r * Math.sin(a)]); } return out; };
/** where a line `side` off an avenue's middle meets a circle of radius r: its angle */
const meet = (ave: number, side: number, r: number) => ave + Math.asin(side / r);
const line = (a: P2, b: P2): P2[] => { const n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / STEP)), out: P2[] = [];
  for (let k = 0; k <= n; k++) out.push([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]); return out; };
const ccw = (a: number, b: number) => { let d = b - a; while (d <= 0) d += Math.PI * 2; return d; };

/** the avenues' angles (engine coords): each 20 degrees before its house, in turn order */
export const avenuesOf = (houses: { x: number; y: number }[]) => houses.map((h) => Math.atan2(h.y, h.x) - 20 * Math.PI / 180).sort((a, b) => a - b);

/** one block loop: out along avenue A's walk (its ccw side), ccw round the outer walk, in along avenue B's walk, back round the inner walk */
export function blockLoop(aves: number[], i: number, span: number): Path {
  const A = aves[i % aves.length], Bv = aves[(i + span) % aves.length], s = WALK.side;
  const aIn = meet(A, s, WALK.inner), aOut = meet(A, s, WALK.outer), bOut = meet(Bv, -s, WALK.outer), bIn = meet(Bv, -s, WALK.inner);
  const pts: P2[] = [], outer: boolean[] = [];
  const push = (q: P2[], o: boolean) => { for (const p of q) { const l = pts[pts.length - 1]; if (l && Math.hypot(l[0] - p[0], l[1] - p[1]) < 1e-4) continue; pts.push(p); outer.push(o); } };
  push(line([WALK.inner * Math.cos(aIn), WALK.inner * Math.sin(aIn)], [WALK.outer * Math.cos(aOut), WALK.outer * Math.sin(aOut)]), false);
  push(arc(WALK.outer, aOut, aOut + ccw(aOut, bOut)), true);
  push(line([WALK.outer * Math.cos(bOut), WALK.outer * Math.sin(bOut)], [WALK.inner * Math.cos(bIn), WALK.inner * Math.sin(bIn)]), false);
  const back = arc(WALK.inner, bIn, bIn - ccw(aIn, bIn)); back.pop(); push(back, false);
  return pathOf(pts, outer, true);
}

/** the way into the hall from a point on a loop: on along the loop to the outer walk, round it to the east road, along the
 *  road's walk to the gate, up the path to the door */
export function exitPath(q: Path, s: number, rev: boolean, hall: Hall): Path {
  const pts: P2[] = [], L = len(q);
  let k = 0; const dir = rev ? -1 : 1;
  for (; k < L + 1; k += STEP) { const a = at(q, s + dir * k); pts.push([a.x, a.y]); if (q.outer[a.i] && k > 0) break; }
  const here = pts[pts.length - 1], th = Math.atan2(here[1], here[0]);
  const gy = hall.gate[1], thg = Math.asin(gy / WALK.outer);
  let d = thg - th; while (d > Math.PI) d -= Math.PI * 2; while (d < -Math.PI) d += Math.PI * 2;
  for (const p of arc(WALK.outer, th, th + d).slice(1)) pts.push(p);
  const join: P2 = [WALK.outer * Math.cos(thg), gy];
  for (const p of line(join, hall.gate).slice(1)) pts.push(p);
  for (const p of line(hall.gate, hall.door).slice(1)) pts.push(p);
  return pathOf(pts, pts.map(() => false), false);
}

/** the walkers for this set of sessions: new live ones get a block of their own, ended ones walk to the hall */
export function makeWalk(aves: number[], hall: Hall) {
  const W = new Map<string, Walker>();
  let first = true;
  const set = (list: FreeSess[]) => {
    const live = new Set(list.filter((x) => x.live).map((x) => x.id));
    for (const x of list) if (x.live && !W.has(x.id)) {
      const h = hash(x.id), i = h % aves.length, span = 1 + ((h >>> 4) % 3), loop = blockLoop(aves, i, span);
      W.set(x.id, { id: x.id, loop, s: ((h >>> 8) % 1000) / 1000 * len(loop), sp: WALK.speed, rev: ((h >>> 12) & 1) === 1, walked: 0, look: (h >>> 14) % 5,
        lane: 0.035, exit: null, e: 0, gone: false, x: 0, y: 0, face: 0 });
    }
    // an ended one walks into the hall; on the first read nobody walks there (they are inside already)
    for (const w of W.values()) if (!live.has(w.id) && !w.exit) { if (first) W.delete(w.id); else { w.exit = exitPath(w.loop, w.s, w.rev, hall); w.e = 0; } }
    first = false;
  };
  const tick = (dt: number) => {
    for (const w of W.values()) {
      const d = w.sp * (w.exit ? 1.7 : 1) * dt; w.walked += d;   // on the way into the hall: a brisk walk
      if (w.exit) { w.e += d; if (w.e >= len(w.exit)) { w.gone = true; W.delete(w.id); continue; } const a = at(w.exit, w.e); w.x = a.x; w.y = a.y; w.face = a.face; continue; }
      w.s += w.rev ? -d : d; const a = at(w.loop, w.s), face = a.face + (w.rev ? Math.PI : 0);
      // keep right: a lane off the walk's middle, to the right of the way it goes
      w.x = a.x + Math.sin(face) * w.lane; w.y = a.y - Math.cos(face) * w.lane; w.face = face;
    }
    return [...W.values()];
  };
  return { set, tick, walkers: () => [...W.values()] };
}
