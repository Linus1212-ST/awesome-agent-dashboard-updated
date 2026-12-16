// @ts-nocheck
// The town (the owner, 2026-12-16: "each building is a project, each floor is a plan"; "2.5D with smooth and vibrant
// texture"; "Warm light, cream"): one tower per project on a warm plaza, one floor band per plan (newest on top), a lit
// window = a session at work on that plan now; the tower's tag carries its name and what waits for you (HTML, kept sharp).
import { pic, type Stage } from "./stage";

export type TownFloor = { id: string; working: number; waits: number };
export type TownTower = { id: string; name: string; colour: string; floors: TownFloor[] };
const W = 1280, H = 720;
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
const shade = (h, k) => "#" + hex(h).map((v) => Math.round(Math.max(0, Math.min(1, v * k)) * 255).toString(16).padStart(2, "0")).join("");

/** The tower's height in tiles for k floors: taller with more plans, capped so every tower fits the view. */
const heightOf = (rows: number, k: number) => Math.max(1.2, Math.min(rows === 1 ? 7 : 7 / rows + 0.8, k * 0.3));
/** Where each tower stands: a grid that fits the view; the tile size shrinks until the tallest tower and the plaza fit. */
export function layout(n: number, most = 1) {
  const cols = n <= 1 ? 1 : n <= 4 ? 2 : n <= 9 ? 3 : n <= 16 ? 4 : 5, rows = Math.ceil(n / cols);
  const foot = n === 1 ? 3.2 : 2.4, span = foot + 1.8, gx = cols * span + 0.4, gy = rows * span + 0.4;
  const Ht = heightOf(rows, most);
  const T = Math.min(46, 1180 / ((gx + gy) * 0.866 + 1), 640 / (Ht + (gx + gy) * 0.5 - 0.9));
  const ox = W / 2 + (gy - gx) * T * 0.433, oy = Math.max(40, 60 + Ht * T - 0.9 * T);
  const P = (x, y, z = 0) => [ox + (x - y) * T * 0.866, oy + (x + y) * T * 0.5 - z * T];
  const spots = Array.from({ length: n }, (_, i) => { const c = i % cols, r = Math.floor(i / cols); return { x: 0.9 + c * span, y: 0.9 + r * span }; });
  return { cols, rows, T, P, foot, spots, gx, gy };
}

function groundSVG(L) {
  const { P, gx, gy, spots, foot } = L;
  const pts = (a) => a.map((p) => p.map((v) => v.toFixed(1)).join(",")).join(" ");
  let s = `<polygon points="${pts([P(-0.6, -0.6), P(gx, -0.6), P(gx, gy), P(-0.6, gy)])}" fill="url(#g)"/>`;
  s += `<polygon points="${pts([P(-0.6, gy), P(gx, gy), P(gx, gy, -0.35), P(-0.6, gy, -0.35)])}" fill="#b8915e"/><polygon points="${pts([P(gx, -0.6), P(gx, gy), P(gx, gy, -0.35), P(gx, -0.6, -0.35)])}" fill="#a07a4a"/>`;
  for (const p of spots) s += `<polygon points="${pts([P(p.x - 0.5, p.y - 0.5), P(p.x + foot + 0.5, p.y - 0.5), P(p.x + foot + 0.5, p.y + foot + 0.5), P(p.x - 0.5, p.y + foot + 0.5)])}" fill="#f3dfc0" stroke="#d9b98c" stroke-width="2"/>`;
  for (let i = 0; i < 9; i++) { const x = (i * 2.7) % gx, y = (i * 4.1) % gy; if (spots.some((p) => x > p.x - 1 && x < p.x + foot + 1 && y > p.y - 1 && y < p.y + foot + 1)) continue; const [a, b] = P(x, y); s += `<ellipse cx="${a}" cy="${b}" rx="${L.T * 0.5}" ry="${L.T * 0.25}" fill="#000" opacity=".08"/><circle cx="${a}" cy="${b - L.T * 0.5}" r="${L.T * 0.45}" fill="#7cbf5a"/><circle cx="${a - L.T * 0.15}" cy="${b - L.T * 0.65}" r="${L.T * 0.25}" fill="#a6db7d"/>`; }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#cfe9b0"/><stop offset="1" stop-color="#a9d48a"/></linearGradient></defs>${s}</svg>`;
}

/** One floor's height in tiles: the tower's height shared by its floors. */
const floorH = (L, n) => heightOf(L.rows, n) / Math.max(1, n);

function towerSVG(L, t: TownTower, spot) {
  const { P, foot } = L, n = Math.max(1, t.floors.length), fh = floorH(L, n);
  const pts = (a) => a.map((p) => p.map((v) => v.toFixed(1)).join(",")).join(" ");
  const x = spot.x, y = spot.y, c = t.colour;
  let s = "";
  for (let i = 0; i < n; i++) {
    const z0 = i * fh, z1 = z0 + fh, k = i % 2 ? 1 : 0.94;
    s += `<polygon points="${pts([P(x, y + foot, z0), P(x + foot, y + foot, z0), P(x + foot, y + foot, z1), P(x, y + foot, z1)])}" fill="${shade("#f6e6cf", k)}"/>`;
    s += `<polygon points="${pts([P(x + foot, y, z0), P(x + foot, y + foot, z0), P(x + foot, y + foot, z1), P(x + foot, y, z1)])}" fill="${shade("#e6c9a3", k)}"/>`;
    if (fh * L.T >= 6) for (let w = 0; w < 3; w++) { const a = foot * (0.12 + w * 0.3); s += `<polygon points="${pts([P(x + a, y + foot, z0 + fh * 0.25), P(x + a + foot * 0.2, y + foot, z0 + fh * 0.25), P(x + a + foot * 0.2, y + foot, z0 + fh * 0.8), P(x + a, y + foot, z0 + fh * 0.8)])}" fill="#cfe0f0"/>`; s += `<polygon points="${pts([P(x + foot, y + a, z0 + fh * 0.25), P(x + foot, y + a + foot * 0.2, z0 + fh * 0.25), P(x + foot, y + a + foot * 0.2, z0 + fh * 0.8), P(x + foot, y + a, z0 + fh * 0.8)])}" fill="#b4c9df"/>`; }
  }
  const top = n * fh;
  s += `<polygon points="${pts([P(x, y, top), P(x + foot, y, top), P(x + foot, y + foot, top), P(x, y + foot, top)])}" fill="${c}"/>`;
  s += `<polygon points="${pts([P(x, y + foot, top), P(x + foot, y + foot, top), P(x + foot, y + foot, top + 0.18), P(x, y + foot, top + 0.18)])}" fill="${shade(c, 0.8)}"/><polygon points="${pts([P(x + foot, y, top), P(x + foot, y + foot, top), P(x + foot, y + foot, top + 0.18), P(x + foot, y, top + 0.18)])}" fill="${shade(c, 0.65)}"/>`;
  s += `<polygon points="${pts([P(x, y + foot, 0), P(x + foot, y + foot, 0), P(x + foot, y + foot, Math.min(top, 0.7)), P(x, y + foot, Math.min(top, 0.7))])}" fill="${shade(c, 0.9)}" opacity=".9"/>`;
  const [da, db] = P(x + foot * 0.5, y + foot, 0); s += `<rect x="${da - L.T * 0.22}" y="${db - L.T * 0.55}" width="${L.T * 0.44}" height="${L.T * 0.5}" rx="4" fill="#5a3a1e"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">${s}</svg>`;
}

/** Runs the town. tags: one element per tower (name + waits), placed in % each frame. hits: the towers' boxes, for taps. */
export async function runTown(st: Stage, towers: TownTower[], tags: Record<string, HTMLElement | null>) {
  const L = layout(towers.length, Math.max(1, ...towers.map((t) => t.floors.length)));
  const ground = await pic(groundSVG(L));
  const gT = st.tex("town:ground:" + towers.length, ground.c);
  const cream = st.solid("#fbf1e1");
  let T = towers;
  const draws = await Promise.all(T.map(async (t, i) => { const r = await pic(towerSVG(L, t, L.spots[i]), true); return { t: st.tex("tower:" + t.id + ":" + t.floors.length + ":" + t.colour, r.c), x0: r.x0, y0: r.y0, w: r.c.width, h: r.c.height }; }));
  let raf = 0, alive = true;
  const frame = (now) => {
    if (!alive) return;
    const t = now / 1000, A = [], G = [];
    const q = (arr, tx, cx, cy, hw, hh, rot, r, g, b, a, add) => arr.push(tx, cx, cy, hw, hh, rot, r, g, b, a, add);
    q(A, cream, 640, 360, 640, 360, 0, 1, 1, 1, 1, 0);
    q(A, gT, 640, 360, 640, 360, 0, 1, 1, 1, 1, 0);
    // back towers first
    const order = T.map((tw, i) => i).sort((a, b) => (L.spots[a].x + L.spots[a].y) - (L.spots[b].x + L.spots[b].y));
    for (const i of order) {
      const d = draws[i], tw = T[i], sp = L.spots[i], n = Math.max(1, tw.floors.length), fh = floorH(L, n);
      q(A, d.t, d.x0 + d.w / 2, d.y0 + d.h / 2, d.w / 2, d.h / 2, 0, 1, 1, 1, 1, 0);
      // lit windows: a floor (plan) with a session at work glows, newest plan on top
      tw.floors.forEach((f, k) => {
        if (!f.working) return;
        const z = (n - 1 - k) * fh + fh * 0.52;
        for (const [ax, ay] of [[sp.x + L.foot * 0.5, sp.y + L.foot], [sp.x + L.foot, sp.y + L.foot * 0.5]]) { const [a, b] = L.P(ax, ay, z); q(G, st.glow, a, b, L.T * 0.9, Math.max(4, fh * L.T * 0.7), 0, 1, 0.82, 0.35, 0.75 + 0.2 * Math.sin(t * 3 + k), 1); }
      });
      const waits = tw.floors.reduce((a, f) => a + f.waits, 0);
      const [tx, ty] = L.P(sp.x + L.foot / 2, sp.y + L.foot / 2, n * fh + 0.5);
      if (waits) q(G, st.glow, tx, ty - 10, 46 + Math.sin(t * 4) * 6, 30, 0, 1, 0.55, 0.2, 0.55, 1);
      const e = tags[tw.id]; if (e) { e.style.left = (tx / 12.8) + "%"; e.style.top = (ty / 7.2) + "%"; }
    }
    st.draw(A.concat(G), now);
    raf = requestAnimationFrame(frame);
  };
  raf = requestAnimationFrame(frame);
  return {
    /** new working / waiting numbers: windows and tags follow on the next frame (floor counts change: open the town again) */
    set: (next: TownTower[]) => { if (next.length === T.length && next.every((x, i) => x.id === T[i].id && x.floors.length === T[i].floors.length)) T = next; },
    hit: (vx: number, vy: number) => { for (let i = T.length - 1; i >= 0; i--) { const d = draws[i]; if (vx >= d.x0 && vx <= d.x0 + d.w && vy >= d.y0 && vy <= d.y0 + d.h) return T[i].id; } return null; },
    /** the tower's door, in view units (1280 x 720): a step into the building zooms through it */
    door: (id: string) => { const i = T.findIndex((x) => x.id === id); if (i < 0) return null; const sp = L.spots[i], [a, b] = L.P(sp.x + L.foot * 0.5, sp.y + L.foot, 0); return { x: a - L.T * 0.22, y: b - L.T * 0.55, w: L.T * 0.44, h: L.T * 0.5 }; },
    stop: () => { alive = false; cancelAnimationFrame(raf); },
  };
}
