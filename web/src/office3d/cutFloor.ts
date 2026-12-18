// The floor inside its building, topless cut, in the 3D town (the owner, 2026-12-18: "the office floor (inside layer) need
// to render the building, the town outside, the environment, use the topless cut style to display the wall the
// environment outside then inside is the office inferior"; picked "B. Near walls low"). Meshes: scripts/town/city3d/
// cut_floor.py (public/town3d/cut.bin + cut.json). The robots keep the approved v5 floor's rules (office3d/floorSim.ts):
// one robot per role ("I only want the avatar as roles not run"), two rows of shared desks ("the robot will come at random
// desk"), a charging dock per role, paths from the dock to one line, then square branches to the desks; a path piece is
// white while a robot rides it, grey when none. A role with a run going works at a free desk and moves between free
// desks; a role with nothing going rides to its dock and charges; PO works while something waits for you.
import type { RoleNow } from "./floorSim";
const ROLES = ["PO", "Leader", "Dev", "DBA", "QA"] as const;
const busyRole = (r: RoleNow) => r.now > 0 || (r.role === "PO" && (r.wait ?? 0) > 0);

export type CutMan = { meshes: { name: string; v0: number; nv: number; i0: number; ni: number; lo: number[]; hi: number[] }[]; vbytes: number;
  wall_h: number; low: number; half: number; inside: number; floor: Record<string, number>; row: number; seat: number; desk_x: number[]; cx: number;
  dock_x: number; dock_y: Record<string, number>; room?: Record<string, number[]>;
  /** per house: the top floor's floor, where the roof starts, the room's outer half size */
  top?: Record<string, number[]> };
type P2 = [number, number];
type Desk = { spot: P2; side: number; x: number };
type Node = { desk?: Desk; role?: string };
type Bot = { role: string; data: RoleNow; ph: "charge" | "work" | "move"; at: Node; to?: Node; until: number; path?: P2[]; L?: number; t0?: number; c0?: number };
export const ROLE_RGB: Record<string, number[]> = { PO: [0.48, 0.3, 0.76], Leader: [0.76, 0.26, 0.1], Dev: [0.18, 0.44, 0.69], DBA: [0.75, 0.54, 0.07], QA: [0.11, 0.56, 0.45] };
const EYE: Record<string, number[]> = { PO: [0.71, 0.55, 1], Leader: [0.35, 0.72, 1], Dev: [0.35, 0.72, 1], DBA: [0.35, 0.72, 1], QA: [0.35, 0.72, 1] };
const SPD = 0.34; // units a second

const plen = (p: P2[]) => p.slice(1).reduce((a, q, i) => a + Math.hypot(q[0] - p[i][0], q[1] - p[i][1]), 0);
const along = (p: P2[], d: number): [number, number, number] => {
  for (let i = 0; i < p.length - 1; i++) { const [x0, y0] = p[i], [x1, y1] = p[i + 1], l = Math.hypot(x1 - x0, y1 - y0);
    if (d <= l) return [x0 + (x1 - x0) * d / l, y0 + (y1 - y0) * d / l, Math.atan2(y1 - y0, x1 - x0)]; d -= l; }
  const n = p.length - 1; return [p[n][0], p[n][1], Math.atan2(p[n][1] - p[n - 1][1], p[n][0] - p[n - 1][0])];
};
const dedup = (p: P2[]) => p.filter((q, i) => !i || q[0] !== p[i - 1][0] || q[1] !== p[i - 1][1]);
const onSeg = (m: P2, a: P2, b: P2) => { const cr = (b[0] - a[0]) * (m[1] - a[1]) - (b[1] - a[1]) * (m[0] - a[0]); if (Math.abs(cr) > 1e-6) return false;
  const d = (m[0] - a[0]) * (b[0] - a[0]) + (m[1] - a[1]) * (b[1] - a[1]); return d >= -1e-6 && d <= (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + 1e-6; };
const rnd = <T,>(a: T[]) => a[Math.floor(Math.random() * a.length)];

/** One floor's robots and route pieces, in the house's own coordinates (x across, y deep, z up from the floor). */
export function makeFloor(man: CutMan) {
  const DX = man.desk_x, CX = man.cx, DK = man.dock_x, DY = man.dock_y, S = man.seat;
  const desks: Desk[] = [-1, 1].flatMap((s) => DX.map((x) => ({ spot: [x, s * S] as P2, side: s, x })));
  // route pieces: each dock's spur, the dock line between docks, the main line between desks, a branch to each desk
  const ys = [...new Set([...Object.values(DY), 0])].sort((a, b) => a - b), xs = [CX, ...[...DX].sort((a, b) => b - a)];
  const pieces: [P2, P2][] = [
    ...Object.values(DY).map((y) => [[CX, y], [DK, y]] as [P2, P2]),
    ...ys.slice(1).map((y, i) => [[CX, ys[i]], [CX, y]] as [P2, P2]),
    ...xs.slice(1).map((x, i) => [[xs[i], 0], [x, 0]] as [P2, P2]),
    ...desks.map((d) => [[d.x, 0], d.spot] as [P2, P2]),
  ];
  const toMain = (n: Node): P2[] => (n.desk ? [n.desk.spot, [n.desk.x, 0]] : [[DK, DY[n.role!]], [CX, DY[n.role!]], [CX, 0]]);
  const pathOf = (a: Node, b: Node) => dedup([...toMain(a), ...toMain(b).reverse()]);
  const busy = new Set<Desk>();
  const free = (cur?: Desk) => desks.filter((d) => !busy.has(d) && d !== cur);
  let bots: Bot[] = [];
  const set = (roles: RoleNow[]) => {
    if (!bots.length) {
      bots = ROLES.map((role) => ({ role, data: roles.find((x) => x.role === role) ?? { role, now: 0, failed: 0, runs: 0 }, ph: "charge", at: { role }, until: 1 + Math.random() * 3 }));
      for (const b of bots.filter((b) => busyRole(b.data))) { const d = rnd(free()); if (!d) break; busy.add(d); b.ph = "work"; b.at = { desk: d }; b.until = 3 + Math.random() * 8; }
    } else for (const b of bots) b.data = roles.find((x) => x.role === b.role) ?? b.data;
  };
  const go = (b: Bot, to: Node, t: number) => { b.path = pathOf(b.at, to); b.to = to; b.L = plen(b.path); b.t0 = t; b.ph = "move"; if (to.desk) busy.add(to.desk); };
  const step = (b: Bot, t: number) => {
    if (b.ph === "move") { if ((t - b.t0!) * SPD >= b.L!) { b.at = b.to!; if (b.to!.desk) { b.ph = "work"; b.until = t + 8 + Math.random() * 6; } else { b.ph = "charge"; b.c0 = t; b.until = t + 6 + Math.random() * 6; } } return; }
    if (t < b.until) return;
    const on = busyRole(b.data);
    if (b.ph === "work") { busy.delete(b.at.desk!); if (!on || Math.random() < 0.15) go(b, { role: b.role }, t); else { const f = free(b.at.desk); if (f.length) go(b, { desk: rnd(f) }, t); else { busy.add(b.at.desk!); b.until = t + 4; } } }
    else if (!on) b.until = t + 5; else { const f = free(); if (f.length) go(b, { desk: rnd(f) }, t); else b.until = t + 3; }
  };
  /** where each robot is now: x, y, z lift, turn, state; and which route pieces are lit */
  const tick = (t: number) => {
    const out = bots.map((b, i) => {
      step(b, t);
      let x: number, y: number, rz: number, lift = 0;
      if (b.ph === "move") { [x, y, rz] = along(b.path!, (t - b.t0!) * SPD); }
      else if (b.ph === "charge") { x = DK - 0.02; y = DY[b.role]; rz = Math.PI; }
      else { const d = b.at.desk!; x = d.spot[0]; y = d.spot[1]; rz = d.side > 0 ? Math.PI / 2 : -Math.PI / 2; }
      const working = b.ph === "work", moving = b.ph === "move";
      // each kind moves its own way (v5: floater hovers, planner sways, tread shakes, cube hops, scrub spins)
      if (b.role === "PO") lift = 0.03 + Math.sin(t * 2.2 + i) * 0.012;
      else if (b.role === "Leader") rz += Math.sin(t * 1.7 + i) * 0.08;
      else if (b.role === "Dev") lift = working ? Math.abs(Math.sin(t * 10)) * 0.004 : 0;
      else if (b.role === "DBA") lift = working ? Math.abs(Math.sin(t * 6)) * 0.03 : 0;
      else if (working) rz += t * 1.5;
      return { role: b.role, x, y, lift, rz, state: b.ph, failed: b.data.failed > 0, moving };
    });
    const live = bots.filter((b) => b.ph === "move").map((b) => b.path!);
    const lit = pieces.map((pc) => { const m: P2 = [(pc[0][0] + pc[1][0]) / 2, (pc[0][1] + pc[1][1]) / 2]; return live.some((p) => p.some((q, i) => i > 0 && onSeg(m, p[i - 1], q))); });
    return { bots: out, lit };
  };
  return { set, tick, pieces, eye: (role: string, failed: boolean) => (failed ? [1, 0.25, 0.2] : EYE[role]) };
}
