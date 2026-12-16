// @ts-nocheck
// The floor's Office view (approved v5, the owner 2026-12-16: "ok great, start working on this look"):
// one robot per role ("I only want the avatar as roles not run"), 2 rows of shared desks ("make me two rows of workstation
// and the robot will come at random desk"), charging docks ("the playing area will become the charging station"), the
// route network: dock line, one main line, square branches ("all path move from dock to one line first ... then use
// square branching to get into workstation"); a piece is white while a robot rides it, grey when none ("if any robot run
// on the path it will be white, if no the grey").
// What the robots do comes from the real runs: a role with a run going works at a free desk and moves between free desks;
// a role with nothing going rides to its dock and charges; PO works while something waits for you.
import * as S from "./scene";
import { pic, type Stage } from "./stage";

export type RoleNow = { role: "PO" | "Leader" | "Dev" | "DBA" | "QA"; now: number; failed: number; runs: number; wait?: number };
export const ROLES = ["PO", "Leader", "Dev", "DBA", "QA"] as const;
const KIND = { PO: "floater", Leader: "planner", Dev: "tread", DBA: "cube", QA: "scrub" };
const EYE = { PO: "#b48cff", Leader: "#5ab8ff", Dev: "#5ab8ff", DBA: "#5ab8ff", QA: "#5ab8ff" };
const K = 720 / 900, X = (1280 - 1228 * K) / 2, Z = 0.9, SPD = 2.4;
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
const along = (pts, d) => { for (let i = 0; i < pts.length - 1; i++) { const [x0, y0] = pts[i], [x1, y1] = pts[i + 1], l = Math.hypot(x1 - x0, y1 - y0); if (d <= l) return [x0 + (x1 - x0) * d / l, y0 + (y1 - y0) * d / l, Math.sign((x1 - x0) - (y1 - y0)) || 1]; d -= l } const p = pts[pts.length - 1]; return [p[0], p[1], 1] };
const plen = (pts) => pts.slice(1).reduce((a, p, i) => a + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);
const rnd = (a) => a[Math.floor(Math.random() * a.length)];
const dedup = (p) => p.filter((q, i) => !i || q[0] !== p[i - 1][0] || q[1] !== p[i - 1][1]);
const onSeg = (p, a, b) => { const cr = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); if (Math.abs(cr) > 1e-6) return false; const d = (p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1]); return d >= -1e-6 && d <= (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + 1e-6 };
const lit = (pc, paths) => { const m = [(pc[0][0] + pc[1][0]) / 2, (pc[0][1] + pc[1][1]) / 2]; return paths.some((p) => p.some((q, i) => i && onSeg(m, p[i - 1], q))) };
export const busyRole = (r: RoleNow) => r.now > 0 || (r.role === "PO" && (r.wait ?? 0) > 0);

async function load(st: Stage, board) {
  const T = async (key, svg, crop = false) => { const r = await pic(svg, crop); return { t: st.tex(key + ":" + svg.length + ":" + svg.slice(-40), r.c), ...r, w: r.c.width, h: r.c.height }; };
  const room = await T("room", S.roomSVG(board));
  const floor = await T("floor5", S.floorSVG5(), true);
  const furn = await Promise.all(S.furniture5().map(async (f, i) => { const r = await T("g" + i, f.svg, true); return { d: f.d, t: r.t, cx: X + (r.x0 + r.w / 2) * K, cy: (r.y0 + r.h / 2) * K, hw: r.w * K / 2, hh: r.h * K / 2 }; }));
  const one = async (svg) => (await T("x", svg)).t;
  return { room, floor, furn, shadow: await one(S.shadowSVG), bang: await one(S.bangSVG), drone: await one(S.droneSVG()), bat: await one(S.batterySVG()),
    cubes: await Promise.all(["#ffd75a", "#5ad1ff", "#3ccf8e"].map((c) => one(S.cubeSVG(c)))) };
}
async function robotTex(st: Stage, role, failed) {
  const eye = failed ? "#ff5a4a" : EYE[role], kind = KIND[role];
  const t = async (o) => st.tex(`k:${role}:${eye}:${o.f ?? 0}:${o.blink ?? 0}`, (await pic(S.kindSVG(kind, role, { eye, ...o }))).c);
  return { eye, fa: await t({ f: 0 }), fb: await t({ f: 1 }), fz: await t({ f: 0, blink: 1 }) };
}

/** Runs the floor on a stage. labels: one element per role (the robot's tag), placed in % of the view each frame. */
export async function runFloor(st: Stage, board, roles: RoleNow[], labels: Record<string, HTMLElement | null>) {
  const A0 = await load(st, board);
  const cream = st.solid("#fbf1e1"), white = st.solid("#ffffff"), glow = st.glow;
  const { MY, CX, PX, DY } = S.N5, D5 = S.desks5, PIE = S.pieces5();
  const toMain = (n) => n.desk ? [n.desk.spot, [n.desk.x, MY]] : [[PX, DY[n.role]], [CX, DY[n.role]], [CX, MY]];
  const pathOf = (a, b) => dedup([...toMain(a), ...toMain(b).reverse()]);
  const busy = new Set();
  const free = (cur) => D5.filter((d) => !busy.has(d) && d !== cur);
  const R = await Promise.all(ROLES.map(async (role) => { const data = roles.find((x) => x.role === role) ?? { role, now: 0, failed: 0, runs: 0 }; return { role, kind: KIND[role], data, ...(await robotTex(st, role, data.failed)) }; }));
  for (const r of R) { r.ph = "charge"; r.at = { role: r.role }; r.until = 1 + Math.random() * 3; r.level = 0.5; }
  for (const r of R.filter((r) => busyRole(r.data))) { const d = rnd(free()); busy.add(d); r.ph = "work"; r.at = { desk: d }; r.until = 3 + Math.random() * 8; }
  const go = (r, to, t) => { r.path = pathOf(r.at, to); r.to = to; r.L = plen(r.path); r.t0 = t; r.ph = "move"; if (to.desk) busy.add(to.desk); };
  const step = (r, t) => {
    if (r.ph === "move") { if ((t - r.t0) * SPD >= r.L) { r.at = r.to; if (r.to.desk) { r.ph = "work"; r.until = t + 8 + Math.random() * 6; } else { r.ph = "charge"; r.level = 0.3; r.c0 = t; r.until = t + 6 + Math.random() * 4; } } return; }
    if (t < r.until) return;
    const on = busyRole(r.data);
    if (r.ph === "work") { busy.delete(r.at.desk); if (!on || Math.random() < 0.15) go(r, { role: r.role }, t); else { const f = free(r.at.desk); if (f.length) go(r, { desk: rnd(f) }, t); else { busy.add(r.at.desk); r.until = t + 4; } } }
    else if (r.ph === "charge") { if (!on) { r.until = t + 5; return; } const f = free(); if (f.length) go(r, { desk: rnd(f) }, t); else r.until = t + 3; }
  };
  const where = (r, t) => {
    step(r, t);
    if (r.ph === "move") { const [x, y, f] = along(r.path, (t - r.t0) * SPD); return { x, y, face: f, state: "move", carry: r.to.desk ? 0 : 1 }; }
    if (r.ph === "charge") return { x: PX, y: DY[r.role], face: 1, state: "charge", level: Math.min(1, r.level + (t - (r.c0 || 0)) / 8) };
    const d = r.at.desk; return { x: d.spot[0], y: d.spot[1], face: 1, state: "work", desk: d };
  };
  const drones = [{ a: [3.2, MY], b: [3.2, 0.7], c: 1, o: 0 }, { a: [7.6, MY], b: [7.6, 0.7], c: 0, o: 3 }];
  let raf = 0, alive = true;
  const scr = (x, y, z = 0) => { const [a, b] = S.P(x, y, z); return [X + a * K, b * K]; };
  const frame = (now) => {
    if (!alive) return;
    const t = now / 1000, A = [], G = [];
    const q = (arr, tx, cx, cy, hw, hh, rot, r, g, b, a, add) => arr.push(tx, cx, cy, hw, hh, rot, r, g, b, a, add);
    q(A, cream, 640, 360, 640, 360, 0, 1, 1, 1, 1, 0);
    q(A, A0.room.t, X + S.SW * K / 2, S.SH * K / 2, S.SW * K / 2, S.SH * K / 2, 0, 1, 1, 1, 1, 0);
    const fl = A0.floor; q(A, fl.t, X + (fl.x0 + fl.w / 2) * K, (fl.y0 + fl.h / 2) * K, fl.w * K / 2, fl.h * K / 2, 0, 1, 1, 1, 1, 0);
    const ws = R.map((r) => where(r, t)), live = R.filter((r) => r.ph === "move").map((r) => r.path);
    const seg = (arr, pa, pb, w, c) => { const [x0, y0] = scr(...pa), [x1, y1] = scr(...pb), L = Math.hypot(x1 - x0, y1 - y0); q(arr, white, (x0 + x1) / 2, (y0 + y1) / 2, L / 2 + w, w, Math.atan2(y1 - y0, x1 - x0), c[0], c[1], c[2], 1, 0); };
    for (const pc of PIE) seg(A, pc[0], pc[1], 6.5, [0.42, 0.35, 0.29]);
    for (const pc of PIE) seg(A, pc[0], pc[1], 4.2, lit(pc, live) ? [1, 1, 1] : [0.66, 0.64, 0.61]);
    for (const [role, y] of Object.entries(DY)) { const [sx, sy] = scr(PX, y); const [cr, cg, cb] = hex(S.RC[role]); q(G, glow, sx, sy - 2, 34, 15, 0, cr, cg, cb, 0.35 + 0.2 * Math.sin(t * 3 + y), 1); }
    const items = A0.furn.map((f) => ({ d: f.d, f }));
    R.forEach((r, i) => { const w = ws[i]; items.push({ d: w.x + w.y - 0.15, r, i, w }); });
    drones.forEach((d, i) => { const u = ((t * 0.18 + d.o / 6) % 1), k = u < 0.5 ? u * 2 : 2 - u * 2, e = k * k * (3 - 2 * k); const x = d.a[0] + (d.b[0] - d.a[0]) * e, y = d.a[1] + (d.b[1] - d.a[1]) * e; items.push({ d: x + y + 0.5, dr: d, x, y, dir: u < 0.5 ? 1 : -1, i }); });
    items.sort((a, b) => a.d - b.d);
    const tags = [];
    for (const it of items) {
      if (it.f) { const f = it.f; q(A, f.t, f.cx, f.cy, f.hw, f.hh, 0, 1, 1, 1, 1, 0); continue; }
      if (it.dr) { const z = 2.3 + Math.sin(t * 3 + it.i) * 0.15; const [sx, sy] = scr(it.x, it.y, z), [gx, gy] = scr(it.x, it.y); q(A, A0.shadow, gx, gy, 22, 6, 0, 1, 1, 1, 0.6, 0); q(A, A0.drone, sx, sy, 24 * it.dir, 21, Math.sin(t * 4 + it.i) * 0.08, 1, 1, 1, 1, 0); q(G, glow, sx, sy - 1, 9, 9, 0, 0.35, 0.8, 1, 0.8, 1);
        if (it.dir > 0) { q(A, A0.cubes[it.dr.c], sx, sy + 26, 9, 9, 0, 1, 1, 1, 1, 0); q(G, glow, sx, sy + 26, 13, 13, 0, 1, 0.9, 0.5, 0.5, 1); } continue; }
      const r = it.r, w = it.w, [sx, sy] = scr(w.x, w.y);
      const working = w.state === "work", moving = w.state === "move", charging = w.state === "charge";
      const fr = Math.floor(t * (working ? 5 : moving ? 7 : 1.5) + it.i) % 2, blink = ((t + it.i * 1.3) % 3.6) < 0.13, tex = blink ? r.fz : (fr ? r.fb : r.fa);
      let lift = 0, rot = 0;
      if (r.kind === "floater") { lift = 16 + Math.sin(t * 2.2 + it.i) * 6; rot = moving ? 0.12 * w.face : Math.sin(t * 1.3) * 0.04; }
      else if (r.kind === "planner") rot = Math.sin(t * 1.7 + it.i) * 0.05 + (moving ? 0.1 * w.face : 0);
      else if (r.kind === "tread") { lift = working ? Math.abs(Math.sin(t * 10)) * 1.5 : 0; rot = moving ? 0.05 * w.face : 0; }
      else if (r.kind === "scrub") { lift = Math.abs(Math.sin(t * 8 + it.i)) * 1.2; rot = working ? Math.sin(t * 3) * 0.06 : 0; }
      else if (r.kind === "cube") lift = working ? Math.abs(Math.sin(t * 6)) * 2 : 0;
      q(A, A0.shadow, sx, sy, 34 * Z * K * (1 - lift / 90), 10 * Z * K * (1 - lift / 90), 0, 1, 1, 1, 0.9, 0);
      q(A, tex, sx, sy - (75 + lift) * Z * K, S.RW * Z * K / 2 * w.face, S.RH * Z * K / 2, rot, 1, 1, 1, 1, 0);
      const [ex, ey] = S.EYE[r.kind], [er, eg, eb] = hex(r.eye); const gx = sx + (ex - 60) * Z * K * w.face, gy = sy - (160 - ey + lift) * Z * K;
      if (!blink) q(G, glow, gx, gy, 16, 9, 0, er, eg, eb, 0.7 + 0.3 * Math.sin(t * 5 + it.i), 1);
      const topY = sy - (160 - ({ floater: 34, tread: 58, cube: 60, scrub: 84, planner: 18 })[r.kind] + lift) * Z * K;
      if (working && r.kind === "tread") for (let k = 0; k < 3; k++) { const ph = (t * 3 + k / 3) % 1; q(G, glow, sx + (18 + ph * 14) * K * w.face, sy - (120 + ph * 30) * Z * K, 4, 4, 0, 1, 0.85, 0.4, 1 - ph, 1); }
      if (working && r.kind === "scrub") { const ang = -0.9 + Math.sin(t * 2.2) * 0.5; q(G, glow, gx + Math.cos(ang) * 26, gy + Math.sin(ang) * 26, 30, 5, ang, 0.4, 1, 0.75, 0.55, 1); }
      if (working && r.kind === "cube") for (let k = 0; k < 3; k++) { const ph = (t * 0.9 + k / 3) % 1; q(A, A0.cubes[k], sx + (k - 1) * 10, sy - (40 + ph * 70) * Z * K, 4 * (1 - ph * 0.4), 4 * (1 - ph * 0.4), 0, 1, 1, 1, 1 - ph, 0); }
      if (working && r.kind === "planner") q(G, glow, gx, gy + 8, 26, 14, 0, 0.3, 0.8, 1, 0.25 + 0.15 * Math.sin(t * 4), 1);
      if (w.carry) q(A, A0.cubes[0], sx + 16 * K, sy - 95 * Z * K, 6, 6, 0, 1, 1, 1, 1, 0);
      const bang = r.data.failed > 0 && !moving;
      if (bang) { const by = topY - 14 + Math.sin(t * 6 + it.i) * 3; q(A, A0.bang, sx, by, 9, 9, 0, 1, 1, 1, 1, 0); q(G, glow, sx, by, 18 + Math.sin(t * 8) * 6, 18 + Math.sin(t * 8) * 6, 0, 1, 0.25, 0.15, 0.85, 1); }
      if (charging) { const bx = sx + 30 * K, by = topY + 10; q(A, A0.bat, bx, by, 15, 8, 0, 1, 1, 1, 1, 0); const lv = Math.min(1, w.level || 0); q(A, white, bx - 11 + 11 * lv, by, 11 * lv, 5, 0, 0.25, 0.75, 0.35, 1, 0);
        q(G, glow, sx, sy - 2, 40, 18, 0, 0.5, 0.9, 1, 0.5 + 0.3 * Math.sin(t * 6), 1); for (let k = 0; k < 2; k++) { const ph = (t * 1.5 + k / 2) % 1; q(G, glow, sx + Math.sin(t * 5 + k) * 8, sy - (ph * 120) * Z * K, 4, 4, 0, 1, 0.9, 0.3, 1 - ph, 1); } }
      tags.push({ r, x: sx, y: topY - (bang ? 26 : 6), state: w.state });
    }
    // tags: placed in % of the view; two tags that meet are pushed apart, never overlap
    const el = (r) => labels[r.role];
    const L = tags.map((g) => ({ ...g, w: (el(g.r)?.offsetWidth ?? 100) * 1280 / Math.max(1, el(g.r)?.parentElement?.offsetWidth ?? 1280), h: (el(g.r)?.offsetHeight ?? 30) * 1280 / Math.max(1, el(g.r)?.parentElement?.offsetWidth ?? 1280) })).sort((a, b) => b.y - a.y);
    for (let i = 0; i < L.length; i++) for (let j = 0; j < i; j++) { const a = L[i], b = L[j]; if (Math.abs(a.x - b.x) < (a.w + b.w) / 2 + 4 && a.y > b.y - b.h - 4 && a.y < b.y + a.h + 4) { a.y = b.y - b.h - 4; j = -1; } }
    for (const g of L) { const e = el(g.r); if (!e) continue; e.style.left = (g.x / 12.8) + "%"; e.style.top = (g.y / 7.2) + "%"; e.dataset.state = g.state; }
    ws.forEach((w, i) => { if (!w.desk) return; const d = w.desk, r = R[i]; const [sx, sy] = d.row === "b" ? scr(d.x, S.N5.BACK - 1.05, 1.1) : scr(d.x, S.N5.FRONT + 0.95, 1.1); const c = hex(r.data.failed ? S.SC.failed : S.SC.now); q(G, glow, sx, sy, 34, 26, 0, c[0], c[1], c[2], 0.5 + 0.25 * Math.sin(t * 3 + i), 1); });
    st.draw(A.concat(G), now);
    raf = requestAnimationFrame(frame);
  };
  raf = requestAnimationFrame(frame);
  return {
    /** new numbers from the records: robots follow at their next turn; a failed run turns the eyes red */
    set: async (next: RoleNow[]) => { for (const r of R) { const d = next.find((x) => x.role === r.role); if (!d) continue; const was = r.data.failed > 0; r.data = d; if ((d.failed > 0) !== was) Object.assign(r, await robotTex(st, r.role, d.failed)); } },
    states: () => Object.fromEntries(R.map((r) => [r.role, r.ph])),
    stop: () => { alive = false; cancelAnimationFrame(raf); },
  };
}
