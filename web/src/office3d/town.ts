// @ts-nocheck
// The town as a city-builder town (the owner, 2026-12-16: "I want it like a town, take the sim city game to setup a town";
// "A. 4 fixed angles (turn 90°)"; "give me multiple house style"; "at least day noon and night"; "Build as shown";
// "B. Our engine, add texture update to it"). One lot per project on a road grid; each project has its own house,
// modelled in Blender and rendered from 16 turns at noon and at night (scripts/town); the town turns a quarter at a time
// with a smooth spin, pans by drag, zooms by wheel or pinch; rain and snow fall. Floors are plans; a warm glow on a house
// is a session at work. Drawn on our engine: the ground (roads, plazas, shadows) is one texture redrawn when the view
// changes (update_texture); houses, trees, lamps, robots and weather are sprites.
import type { Stage } from "./stage";

export type TownFloor = { id: string; working: number; waits: number };
export type TownTower = { id: string; name: string; colour: string; floors: TownFloor[] };
export type Tod = "noon" | "night";
export type Wx = "clear" | "rain" | "snow";
const W = 1280, H = 720;

/** The house style of each project (our own designs, picked from what each project is). */
const STYLE: Record<string, string> = { kai: "core", core: "core", "hayaku-desktop-avatar": "hayaku", choinao: "choinao", "ph-th-tactics": "phetho",
  "o-n-t-u-train-story": "doantau", toangtown: "toangtown", "falling-block-puzzle": "falling", "kpi-pwa": "kpi", ivss: "ivss" };
const styleOf = (id: string, i: number) => STYLE[id] ?? ["core", "kpi", "falling", "hayaku"][i % 4];

// ---- the map: lots in a grid, a road in every gap ----
const FOOT = 2.4, SPAN = FOOT + 1.8, PAD = 0.5, ROAD = 0.8, T0 = 40, SUN = [0.55, -0.35];
function mapOf(n: number) {
  const cols = n <= 1 ? 1 : n <= 4 ? 2 : n <= 9 ? 3 : n <= 16 ? 4 : 5, rows = Math.ceil(n / cols);
  const spots = Array.from({ length: n }, (_, i) => ({ x: 0.9 + (i % cols) * SPAN, y: 0.9 + Math.floor(i / cols) * SPAN }));
  const GX = cols * SPAN + 0.4, GY = rows * SPAN + 0.4;
  const rx = Array.from({ length: cols + 1 }, (_, c) => 0.9 + c * SPAN - PAD - ROAD), ry = Array.from({ length: rows + 1 }, (_, r) => 0.9 + r * SPAN - PAD - ROAD);
  return { cols, rows, spots, GX, GY, CX: (GX - 0.6) / 2, CY: (GY - 0.6) / 2, rx, ry };
}

async function loadImg(src: string): Promise<HTMLImageElement> { const im = new Image(); im.src = src; await im.decode(); return im; }
const canvasOf = (im: HTMLImageElement) => { const c = document.createElement("canvas"); c.width = im.width; c.height = im.height; c.getContext("2d")!.drawImage(im, 0, 0); return c; };
let manifest: Promise<{ px_per_unit: number; sprites: Record<string, [string, number, number, number, number][]> }> | null = null;
const base = "/town/";

export async function runTown(st: Stage, towers: TownTower[], tags: Record<string, HTMLElement | null>) {
  manifest ??= fetch(base + "town.json").then((r) => r.json());
  const man = await manifest, SPX = man.px_per_unit;
  let T = towers;
  const M = mapOf(T.length);
  const hr = new Date().getHours();
  const view = { ang: 0, to: 0, spin: null as null | { from: number; to: number; t0: number }, zoom: 1, px: 0, py: 0, tod: (hr >= 6 && hr < 18 ? "noon" : "night") as Tod, wx: "clear" as Wx };
  // fit the whole town in the view at any angle
  const fit = () => { const bw = (M.GX + M.GY + 1.2) * 0.866 * T0, bh = ((M.GX + M.GY + 1.2) * 0.5 + 3.4) * T0; view.zoom = Math.max(0.3, Math.min(2.5, Math.min((W - 24) / bw, (H - 40) / bh))); view.px = 0; view.py = 3.4 * T0 * view.zoom * 0.3; };
  fit();
  const rot = (x, y) => { const c = Math.cos(view.ang), s = Math.sin(view.ang), dx = x - M.CX, dy = y - M.CY; return [M.CX + dx * c - dy * s, M.CY + dx * s + dy * c]; };
  const P = (x, y, z = 0) => { const [a, b] = rot(x, y), t = T0 * view.zoom; return [W / 2 + view.px + (a - b - (M.CX - M.CY)) * t * 0.866, H / 2 + 20 + view.py + (a + b - (M.CX + M.CY)) * t * 0.5 - z * t]; };
  const depth = (x, y) => { const [a, b] = rot(x, y); return a + b; };
  const heightOf = (i) => { const k = T[i].floors.length; return styleOf(T[i].id, i) === "core" ? Math.max(1.2, Math.min(7 / M.rows + 0.8, k * 0.3)) : 1.6; };

  // ---- house pictures: the turn in use first, the others a few per frame ----
  const tex: Record<string, (number | null)[]> = {}, want: [string, number][] = [];
  const pics = async (name: string, k: number) => {
    const row = man.sprites[name]; if (!row) return; tex[name] ??= Array(row.length).fill(null);
    if (tex[name][k] !== null) return; tex[name][k] = -1;
    try { const im = await loadImg(base + row[k][0]); if (alive) tex[name][k] = st.tex("town:" + name + ":" + k, canvasOf(im)); } catch { tex[name][k] = null; }
  };
  const need = (name: string, k: number) => { const t = tex[name]?.[k]; if ((t === undefined || t === null) && !want.some(([n, j]) => n === name && j === k)) want.push([name, k]); };
  const N = 16, kOf = () => ((Math.round(view.ang / (2 * Math.PI / N)) % N) + N) % N;
  let alive = true;
  await Promise.all([...T.map((t, i) => pics(styleOf(t.id, i) + "-" + view.tod, kOf())), pics("tree", 0), pics("lamp", 0)]);

  // ---- the ground: drawn on a canvas, sent to the engine as one texture when the view changes ----
  const gc = document.createElement("canvas"), g = gc.getContext("2d", { willReadFrequently: true })!;
  let gTex: number | null = null, gKey = "", gHi = 0;
  const poly = (pts, fill, stroke?, lw?) => { g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath(); if (fill) { g.fillStyle = fill; g.fill(); } if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw || 2; g.stroke(); } };
  const quad = (x0, y0, x1, y1, z = 0) => [P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)];
  const grad = (pts, c0, c1) => { const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]); const gr = g.createLinearGradient(Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)); gr.addColorStop(0, c0); gr.addColorStop(1, c1); return gr; };
  const hull = (pts) => { pts = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]); const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); const lo = [], up = [];
    for (const p of pts) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
    for (const p of pts.slice().reverse()) { while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); } return lo.slice(0, -1).concat(up.slice(0, -1)); };
  let grass: CanvasPattern | null = null;
  const drawGround = (scale: number) => {
    gc.width = Math.round(W * scale); gc.height = Math.round(H * scale); g.setTransform(scale, 0, 0, scale, 0, 0);
    const night = view.tod === "night", t = T0 * view.zoom, { GX, GY, rx, ry, spots } = M;
    const vg = g.createRadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, W * 0.75); vg.addColorStop(0, night ? "#2a3354" : "#fff4dd"); vg.addColorStop(1, night ? "#121729" : "#ead8bd"); g.fillStyle = vg; g.fillRect(0, 0, W, H);
    if (night) { g.fillStyle = "rgba(255,255,255,.6)"; for (let i = 0; i < 80; i++) g.fillRect((i * 137) % W, (i * 71) % (H * 0.5), 1.4, 1.4); }
    const E = [[-0.6, -0.6], [GX, -0.6], [GX, GY], [-0.6, GY]];
    for (let i = 0; i < 4; i++) { const a = E[i], b = E[(i + 1) % 4], [a0, b0] = rot(a[0], a[1]), [a1, b1] = rot(b[0], b[1]), nx = b1 - b0, ny = -(a1 - a0); if (nx + ny <= 0) continue;
      const f = [P(a[0], a[1]), P(b[0], b[1]), P(b[0], b[1], -0.45), P(a[0], a[1], -0.45)]; poly(f, grad(f, nx > ny ? "#b08452" : "#c79d68", nx > ny ? "#7d5a34" : "#9a7448")); }
    if (!grass) { const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d")!; x.fillStyle = "#b9df98"; x.fillRect(0, 0, 64, 64); for (let i = 0; i < 260; i++) { x.fillStyle = ["#a9d48a", "#c7e8a8", "#9fcf7d", "#d2edb6"][i % 4]; x.fillRect((i * 37) % 64, (i * 53 + i * i) % 64, 2, 3); } grass = g.createPattern(c, "repeat"); }
    poly(quad(-0.6, -0.6, GX, GY), grass);
    const SW = 0.16;
    rx.forEach((x) => { poly(quad(x - SW, -0.6, x + ROAD + SW, GY), "#efe4d2"); poly(quad(x - SW, -0.6, x - SW + 0.03, GY), "#cdbca2"); poly(quad(x + ROAD + SW - 0.03, -0.6, x + ROAD + SW, GY), "#cdbca2"); });
    ry.forEach((y) => { poly(quad(-0.6, y - SW, GX, y + ROAD + SW), "#efe4d2"); poly(quad(-0.6, y - SW, GX, y - SW + 0.03), "#cdbca2"); poly(quad(-0.6, y + ROAD + SW - 0.03, GX, y + ROAD + SW), "#cdbca2"); });
    rx.forEach((x) => poly(quad(x, -0.6, x + ROAD, GY), "#9d9389")); ry.forEach((y) => poly(quad(-0.6, y, GX, y + ROAD), "#9d9389"));
    g.setLineDash([t * 0.22, t * 0.18]); g.lineWidth = Math.max(1, t * 0.035); g.strokeStyle = "#f4e7b0";
    rx.forEach((x) => { g.beginPath(); g.moveTo(...P(x + ROAD / 2, -0.6)); g.lineTo(...P(x + ROAD / 2, GY)); g.stroke(); });
    ry.forEach((y) => { g.beginPath(); g.moveTo(...P(-0.6, y + ROAD / 2)); g.lineTo(...P(GX, y + ROAD / 2)); g.stroke(); }); g.setLineDash([]);
    rx.forEach((x) => ry.forEach((y) => { poly(quad(x, y, x + ROAD, y + ROAD), "#a59a8f");
      for (let k = 0; k < 5; k++) { const u = 0.06 + k * 0.15; poly(quad(x + u, y - 0.3, x + u + 0.08, y - 0.05), "#f6f1e7"); poly(quad(x + u, y + ROAD + 0.05, x + u + 0.08, y + ROAD + 0.3), "#f6f1e7"); poly(quad(x - 0.3, y + u, x - 0.05, y + u + 0.08), "#f6f1e7"); poly(quad(x + ROAD + 0.05, y + u, x + ROAD + 0.3, y + u + 0.08), "#f6f1e7"); } }));
    spots.forEach((p) => { const q = quad(p.x - PAD, p.y - PAD, p.x + FOOT + PAD, p.y + FOOT + PAD); poly(q, grad(q, "#f6e5c8", "#ead2ad"), "#cfae80", 2);
      g.strokeStyle = "rgba(190,160,120,.35)"; g.lineWidth = 1; for (let k = 1; k < 7; k++) { const u = -PAD + k * (FOOT + 2 * PAD) / 7; g.beginPath(); g.moveTo(...P(p.x + u, p.y - PAD)); g.lineTo(...P(p.x + u, p.y + FOOT + PAD)); g.stroke(); g.beginPath(); g.moveTo(...P(p.x - PAD, p.y + u)); g.lineTo(...P(p.x + FOOT + PAD, p.y + u)); g.stroke(); } });
    spots.forEach((p, i) => { const h = heightOf(i), dx = SUN[0] * h, dy = SUN[1] * h, pts = [[p.x, p.y], [p.x + FOOT, p.y], [p.x + FOOT, p.y + FOOT], [p.x, p.y + FOOT]];
      poly(hull(pts.concat(pts.map(([a, b]) => [a + dx, b + dy])).map(([a, b]) => P(a, b))), "rgba(60,40,20,.16)"); });
    if (night) { g.fillStyle = "rgba(14,22,52,.62)"; g.fillRect(0, 0, W, H); }
    if (view.wx === "rain") { g.fillStyle = "rgba(60,80,110,.16)"; g.fillRect(0, 0, W, H); }
    if (view.wx === "snow") { g.fillStyle = "rgba(255,255,255,.14)"; g.fillRect(0, 0, W, H); }
    gTex = st.put(gTex, gc);
  };
  const viewKey = () => [view.ang.toFixed(4), view.zoom.toFixed(4), view.px.toFixed(1), view.py.toFixed(1), view.tod, view.wx].join("|");

  // ---- small pictures made once: a robot, a rain streak ----
  const mk = (w, h, f) => { const c = document.createElement("canvas"); c.width = w; c.height = h; f(c.getContext("2d")!); return c; };
  const botT = st.tex("town:bot", mk(64, 96, (x) => { const gr = x.createRadialGradient(26, 40, 2, 32, 52, 34); gr.addColorStop(0, "#fff"); gr.addColorStop(0.6, "#eef1f5"); gr.addColorStop(1, "#bfc6d1"); x.fillStyle = gr; x.beginPath(); x.ellipse(32, 62, 18, 26, 0, 0, 7); x.fill(); x.beginPath(); x.ellipse(32, 30, 17, 13, 0, 0, 7); x.fill(); x.fillStyle = "#0b0f18"; x.beginPath(); x.ellipse(32, 30, 13, 8, 0, 0, 7); x.fill(); x.fillStyle = "#6fd3ff"; x.beginPath(); x.ellipse(27, 30, 3.5, 2, -0.3, 0, 7); x.ellipse(37, 30, 3.5, 2, 0.3, 0, 7); x.fill(); }));
  const dropT = st.tex("town:drop", mk(4, 32, (x) => { const gr = x.createLinearGradient(0, 0, 0, 32); gr.addColorStop(0, "rgba(255,255,255,0)"); gr.addColorStop(1, "rgba(255,255,255,.9)"); x.fillStyle = gr; x.fillRect(1, 0, 2, 32); }));
  const fr = (v) => v - Math.floor(v), DROPS = Array.from({ length: 360 }, (_, i) => ({ x: fr(Math.sin(i * 12.9898) * 43758.5), y: fr(Math.sin(i * 78.233) * 24634.6), s: 0.6 + fr(Math.sin(i * 3.7) * 9173.1) * 0.8 }));

  let raf = 0;
  const frame = (now) => {
    if (!alive) return;
    const t = now / 1000;
    if (view.spin) { const u = Math.min(1, (now - view.spin.t0) / 450), e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2; view.ang = view.spin.from + (view.spin.to - view.spin.from) * e; if (u >= 1) { view.ang = view.spin.to; view.spin = null; } }
    // the ground: plain resolution while it moves, sharper once it rests
    const key = viewKey();
    if (key !== gKey) { drawGround(1); gKey = key; gHi = now + 160; } else if (gHi && now > gHi) { drawGround(1.5); gHi = 0; }
    for (let n = 0; n < 2 && want.length; n++) { const [nm, k] = want.shift()!; void pics(nm, k); }
    const A = [], G = [], q = (arr, tx, cx, cy, hw, hh, r, cr, cg, cb, a, add) => arr.push(tx, cx, cy, hw, hh, r, cr, cg, cb, a, add);
    q(A, gTex, W / 2, H / 2, W / 2, H / 2, 0, 1, 1, 1, 1, 0);
    const night = view.tod === "night", zt = T0 * view.zoom, s = zt / SPX;
    const items: { d: number; f: () => void }[] = [];
    // houses: the turn that matches the angle, cross-faded into the next one while the town spins
    const step = 2 * Math.PI / N, qa = ((view.ang / step) % N + N) % N, k0 = Math.floor(qa), w1 = qa - k0, k1 = (k0 + 1) % N;
    T.forEach((tw, i) => {
      const p = M.spots[i], name = styleOf(tw.id, i) + "-" + view.tod, row = man.sprites[name];
      items.push({ d: depth(p.x + FOOT / 2, p.y + FOOT / 2) + FOOT * 0.5, f: () => {
        if (row) {
          const [cx, cy] = P(p.x + FOOT / 2, p.y + FOOT / 2, 0);
          const put = (k, a) => { const tx = tex[name]?.[k]; if (tx === undefined || tx === null) { need(name, k); return false; } if (tx < 0) return false; if (a > 0) { const [, ox, oy, iw, ih] = row[k]; q(A, tx, cx + (iw / 2 - ox) * s, cy + (ih / 2 - oy) * s, iw / 2 * s, ih / 2 * s, 0, 1, 1, 1, a, 0); } return true; };
          if (!put(k0, 1)) put(k1, 1);
          if (w1 > 0.001) put(k1, w1);
        }
        const at = tw.floors.reduce((a, f) => a + f.working, 0);
        if (at) { const [gx, gy] = P(p.x + FOOT / 2, p.y + FOOT / 2, heightOf(i) * 0.5); q(G, st.glow, gx, gy, zt * 1.6, zt * 1.2, 0, 1, 0.82, 0.4, 0.55 + 0.2 * Math.sin(t * 3 + i), 1); }
        const waits = tw.floors.reduce((a, f) => a + f.waits, 0);
        const [tx, ty] = P(p.x + FOOT / 2, p.y + FOOT / 2, heightOf(i) + 1.0);
        if (waits) q(G, st.glow, tx, ty, 46 + Math.sin(t * 4) * 6, 30, 0, 1, 0.55, 0.2, 0.55, 1);
        const e = tags[tw.id]; if (e) { e.style.left = (tx / 12.8) + "%"; e.style.top = (ty / 7.2) + "%"; }
      } });
    });
    const prop = (nm, x, y, sc) => { const tx = tex[nm]?.[0], row = man.sprites[nm]; if (!row || tx === undefined || tx === null || tx < 0) return; const [, ox, oy, iw, ih] = row[0], [a, b] = P(x, y), ss = s * sc, k = night ? 0.42 : 1;
      q(A, tx, a + (iw / 2 - ox) * ss, b + (ih / 2 - oy) * ss, iw / 2 * ss, ih / 2 * ss, 0, k, k, night ? k * 1.1 : 1, 1, 0); };
    M.rx.forEach((x, i) => M.ry.forEach((y, j) => { if ((i + j) % 2 === 0) items.push({ d: depth(x - 0.25, y - 0.25), f: () => prop("tree", x - 0.25, y - 0.25, 1.15) }); items.push({ d: depth(x + ROAD + 0.1, y + ROAD + 0.1), f: () => prop("lamp", x + ROAD + 0.1, y + ROAD + 0.1, 1) }); }));
    for (let b = 0; b < 5; b++) { const ax = b % 2, line = b % (ax ? M.ry.length : M.rx.length), L = ax ? M.GX + 0.6 : M.GY + 0.6, sp = ((t * (0.06 + 0.02 * b) * 10 + b * 3) % L) - 0.6;
      const x = ax ? sp : M.rx[line] + ROAD * 0.7, y = ax ? M.ry[line] + ROAD * 0.3 : sp;
      items.push({ d: depth(x, y), f: () => { const [a, c] = P(x, y, 0.38 + 0.05 * Math.sin(t * 4 + b)); q(A, botT, a, c - zt * 0.1, zt * 0.2, zt * 0.3, 0, 1, 1, 1, 1, 0); if (night) q(G, st.glow, a, c - zt * 0.15, zt * 0.35, zt * 0.2, 0, 0.45, 0.8, 1, 0.6, 1); } }); }
    items.sort((a, b) => a.d - b.d).forEach((o) => o.f());
    if (night) M.rx.forEach((x) => M.ry.forEach((y) => { const [a, b] = P(x + ROAD + 0.1, y + ROAD + 0.1, 0); q(G, st.glow, a, b, zt * 1.3, zt * 0.7, 0, 1, 0.78, 0.47, 0.45, 1); }));
    // weather over everything
    if (view.wx === "rain") DROPS.forEach((d) => q(G, dropT, (d.x * W + t * 90 * d.s) % W, (d.y * H + t * 900 * d.s) % H, 1.2, 9 * d.s, 0.25, 0.85, 0.9, 1, night ? 0.4 : 0.55, 1));
    if (view.wx === "snow") DROPS.forEach((d, i) => q(G, st.glow, ((d.x * W + Math.sin(t * 0.8 + i) * 20) % W + W) % W, (d.y * H + t * 40 * d.s) % H, 2 + d.s * 2, 2 + d.s * 2, 0, 1, 1, 1, 0.9, 1));
    st.draw(A.concat(G), now);
    raf = requestAnimationFrame(frame);
  };
  raf = requestAnimationFrame(frame);

  const front = (i: number) => { // the side of the house nearest the viewer: its door is the one to zoom through
    const p = M.spots[i], C = [[p.x, p.y], [p.x + FOOT, p.y], [p.x + FOOT, p.y + FOOT], [p.x, p.y + FOOT]]; let best = C[0], bs = -9;
    for (let k = 0; k < 4; k++) { const a = C[k], b = C[(k + 1) % 4], [a0, b0] = rot(a[0], a[1]), [a1, b1] = rot(b[0], b[1]), nx = (b1 - b0) / FOOT, ny = -(a1 - a0) / FOOT; if (nx + ny > bs) { bs = nx + ny; best = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; } }
    return best; };
  return {
    /** new working / waiting numbers: lights and tags follow on the next frame (towers added: open the town again) */
    set: (next: TownTower[]) => { if (next.length === T.length && next.every((x, i) => x.id === T[i].id)) T = next; },
    hit: (vx: number, vy: number) => {
      const order = T.map((_, i) => i).sort((a, b) => depth(M.spots[b].x, M.spots[b].y) - depth(M.spots[a].x, M.spots[a].y));
      for (const i of order) { const p = M.spots[i], h = heightOf(i); const c = [[p.x, p.y], [p.x + FOOT, p.y], [p.x + FOOT, p.y + FOOT], [p.x, p.y + FOOT]].flatMap(([x, y]) => [P(x, y), P(x, y, h)]);
        const xs = c.map((v) => v[0]), ys = c.map((v) => v[1]); if (vx >= Math.min(...xs) && vx <= Math.max(...xs) && vy >= Math.min(...ys) - 30 && vy <= Math.max(...ys)) return T[i].id; }
      return null; },
    /** the door you can see, in view units (1280 x 720): a step into the building zooms through it */
    door: (id: string) => { const i = T.findIndex((x) => x.id === id); if (i < 0) return null; const [fx, fy] = front(i), [a, b] = P(fx, fy, 0), t = T0 * view.zoom; return { x: a - t * 0.22, y: b - t * 0.55, w: t * 0.44, h: t * 0.5 }; },
    /** a quarter turn, d = 1 right or -1 left; returns the side the view now faces */
    turn: (d: number) => { if (view.spin) return null; const from = view.to; view.to += d * Math.PI / 2; view.spin = { from, to: view.to, t0: performance.now() };
      const kt = Math.round(view.to / (2 * Math.PI / N)); for (let j = 0; j <= 4; j++) T.forEach((tw, i) => need(styleOf(tw.id, i) + "-" + view.tod, ((kt - d * j) % N + N) % N));
      return ["North", "East", "South", "West"][((Math.round(view.to / (Math.PI / 2)) % 4) + 4) % 4]; },
    time: (tod: Tod) => { view.tod = tod; T.forEach((tw, i) => { void pics(styleOf(tw.id, i) + "-" + tod, kOf()); }); },
    weather: (w: Wx) => { view.wx = w; },
    state: () => ({ tod: view.tod, wx: view.wx }),
    pan: (dx: number, dy: number) => { view.px += dx; view.py += dy; },
    zoomAt: (f: number, vx: number, vy: number) => { const z0 = view.zoom; view.zoom = Math.max(0.3, Math.min(2.5, view.zoom * f)); const k = view.zoom / z0, mx = vx - W / 2 - view.px, my = vy - H / 2 - 20 - view.py; view.px -= mx * (k - 1); view.py -= my * (k - 1); },
    fit,
    stop: () => { alive = false; cancelAnimationFrame(raf); },
  };
}
