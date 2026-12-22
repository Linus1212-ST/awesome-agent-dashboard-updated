// The town in real 3D on our engine (mode 4). The owner, 2026-12-17: "B: Full 3D town in our engine" (over the older
// "A. 4 fixed angles (turn 90°)") and "Build as shown" for city v3: "spacing the building apart ... the garden the pond and
// other amusement to full fill the emptiness", "maybe can add the globe in the middle for more fun", "no unused house".
// The city is modelled in Blender (scripts/town/city3d: globe plaza, houses on a ring, avenues, ponds, gardens, rides,
// river and harbour) and exported as meshes (public/town3d/city.bin + city.json). Here: a free camera (drag turns and
// tilts, Shift or right drag pans, wheel or pinch zooms), cars on the rings and avenues, robots walking, the Ferris wheel,
// the carousel and the globe turning, noon and night (lamps on), rain and snow. One house per project, nothing else.
import type { Stage } from "./stage";
import { styleOf, type Tod } from "./styles";
import { makeFloor, ROLE_RGB, RIG, poseOf, type CutMan, type Nav } from "./cutFloor";
import type { RoleNow } from "./floorSim";
import { avenuesOf, makeWalk, type FreeSess, type Hall } from "./freeWalk";
import { grownTown, greenOf, chainsOf, type Grow } from "./grow";
export type TownFloor = { id: string; working: number; waits: number };
export type TownTower = { id: string; name: string; colour: string; floors: TownFloor[] };
export type Wx = "clear" | "rain" | "snow";
export type { Tod };

type M3 = { name: string; v0: number; nv: number; i0: number; ni: number; lo: number[]; hi: number[]; pivot: number[] };
type Man = { meshes: M3[]; houses: { id: string; x: number; y: number; mesh: string }[]; robots: number[][];
  cars: { x: number; y: number; ang: number; col: string; bus: boolean }[]; cabins: { x: number; y: number; z: number; col: string }[];
  lights: [number, number, number, number, string][]; extra_slots: number[][]; rings: { plaza: number; inner: number; house: number; outer: number; half: number };
  ferris: number[]; carousel: number[]; vbytes: number; hall?: Hall;
  /** the grown town (grow.ts): the streets and house places past the ring; which way each piece of land outside the ring
   *  moves out, and the piece each night light belongs to */
  grow?: Grow; zones?: Record<string, number[]>; light_zone?: string[] };
const VW = 1280, VH = 720, INST = 24, FOV = 32 * Math.PI / 180;
const base = "/town3d/";
let assets: Promise<{ man: Man; bin: ArrayBuffer }> | null = null;

// ---- small matrix helpers (column major, z up, WebGPU depth 0..1) ----
type V3 = [number, number, number];
const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const norm = (a: V3): V3 => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const mul = (a: number[], b: number[]) => { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; };
const look = (eye: V3, at: V3, up: V3 = [0, 0, 1]) => { const z = norm(sub(eye, at)), x = norm(cross(up, z)), y = cross(z, x);
  return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1]; };
const persp = (fov: number, a: number, n: number, f: number) => { const t = 1 / Math.tan(fov / 2); return [t / a, 0, 0, 0, 0, t, 0, 0, 0, 0, f / (n - f), -1, 0, 0, n * f / (n - f), 0]; };
const ortho = (h: number, n: number, f: number) => [1 / h, 0, 0, 0, 0, 1 / h, 0, 0, 0, 0, 1 / (n - f), 0, 0, 0, n / (n - f), 1];
const xf = (m: number[], p: number[]) => [0, 1, 2, 3].map((r) => m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r] * (p[3] ?? 1));
// one scratch matrix, filled in place each call (the frame loop makes no garbage: no pauses for the collector)
const MT = new Array<number>(16).fill(0);
const trs = (x: number, y: number, z: number, rz = 0, ry = 0, s = 1) => { const cz = Math.cos(rz), sz = Math.sin(rz), cy = Math.cos(ry), sy = Math.sin(ry);
  // R = Rz * Ry
  MT[0] = cz * cy * s; MT[1] = sz * cy * s; MT[2] = -sy * s; MT[3] = 0; MT[4] = -sz * s; MT[5] = cz * s; MT[6] = 0; MT[7] = 0;
  MT[8] = cz * sy * s; MT[9] = sz * sy * s; MT[10] = cy * s; MT[11] = 0; MT[12] = x; MT[13] = y; MT[14] = z; MT[15] = 1; return MT; };
/** a turn round z with its own scale on each axis (a route piece stretched to its length) */
const trsS = (x: number, y: number, z: number, rz: number, sx: number, sy: number, sz: number) => { const c = Math.cos(rz), s = Math.sin(rz);
  MT[0] = c * sx; MT[1] = s * sx; MT[2] = 0; MT[3] = 0; MT[4] = -s * sy; MT[5] = c * sy; MT[6] = 0; MT[7] = 0;
  MT[8] = 0; MT[9] = 0; MT[10] = sz; MT[11] = 0; MT[12] = x; MT[13] = y; MT[14] = z; MT[15] = 1; return MT; };
const hex = (h: string) => { const n = parseInt(h.slice(1), 16); return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255].map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)); };

/** a mesh made here (rain streak, snow flake): boxes in the engine's vertex layout; flag 3 = drawn unlit, no shadow */
function boxMesh(w: number, d: number, h: number, rgb: number[], emit: number) {
  const v = new ArrayBuffer(24 * 24), dv = new DataView(v), idx: number[] = []; let k = 0;
  const faces: [V3, V3[]][] = [[[0, 0, 1], [[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]]], [[0, 0, -1], [[-1, 1, -1], [1, 1, -1], [1, -1, -1], [-1, -1, -1]]],
    [[1, 0, 0], [[1, -1, -1], [1, 1, -1], [1, 1, 1], [1, -1, 1]]], [[-1, 0, 0], [[-1, 1, -1], [-1, -1, -1], [-1, -1, 1], [-1, 1, 1]]],
    [[0, 1, 0], [[1, 1, -1], [-1, 1, -1], [-1, 1, 1], [1, 1, 1]]], [[0, -1, 0], [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1]]]];
  for (const [n, q] of faces) {
    const b = k; for (const p of q) { const o = k * 24; dv.setFloat32(o, p[0] * w / 2, true); dv.setFloat32(o + 4, p[1] * d / 2, true); dv.setFloat32(o + 8, p[2] * h / 2, true);
      [n[0], n[1], n[2], 0].forEach((c, j) => dv.setInt8(o + 12 + j, Math.round(c * 127)));
      [...rgb.map((c) => Math.round(c * 255)), Math.round(emit / 8 * 255)].forEach((c, j) => dv.setUint8(o + 16 + j, c));
      [200, 0, 180, 0].forEach((c, j) => dv.setUint8(o + 20 + j, c)); k++; }
    idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
  }
  return { v: new Uint8Array(v), i: new Uint32Array(idx) };
}
/** a lit slab made here: x, y in -1..1 (a square, or round with 48 sides), z 0..1; colour in sRGB bytes, roughness 0..1 */
function slabMesh(round: boolean, rgb: number[], rough: number) {
  const ring: number[][] = round ? Array.from({ length: 48 }, (_, i) => [Math.cos(i * Math.PI / 24), Math.sin(i * Math.PI / 24)]) : [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  const vs: number[][] = [], idx: number[] = [], n = ring.length;
  const at = (x: number, y: number, z: number, nx: number, ny: number, nz: number) => { vs.push([x, y, z, nx, ny, nz]); return vs.length - 1; };
  const top = ring.map(([x, y]) => at(x, y, 1, 0, 0, 1)), bot = ring.map(([x, y]) => at(x, y, 0, 0, 0, -1));
  for (let i = 1; i < n - 1; i++) { idx.push(top[0], top[i], top[i + 1], bot[0], bot[i + 1], bot[i]); }
  for (let i = 0; i < n; i++) { const [x0, y0] = ring[i], [x1, y1] = ring[(i + 1) % n], mx = (x0 + x1) / 2, my = (y0 + y1) / 2, l = Math.hypot(mx, my) || 1;
    const a = at(x0, y0, 0, mx / l, my / l, 0), b = at(x1, y1, 0, mx / l, my / l, 0), c = at(x1, y1, 1, mx / l, my / l, 0), d = at(x0, y0, 1, mx / l, my / l, 0); idx.push(a, b, c, a, c, d); }
  const v = new ArrayBuffer(vs.length * 24), dv = new DataView(v);
  vs.forEach((q, k) => { const o = k * 24; for (let j = 0; j < 3; j++) dv.setFloat32(o + j * 4, q[j], true);
    [q[3], q[4], q[5], 0].forEach((c, j) => dv.setInt8(o + 12 + j, Math.round(c * 127))); [...rgb, 0].forEach((c, j) => dv.setUint8(o + 16 + j, c));
    [Math.round(rough * 255), 0, 0, 0].forEach((c, j) => dv.setUint8(o + 20 + j, c)); });
  return { v: new Uint8Array(v), i: new Uint32Array(idx) };
}

export async function runTown3d(st: Stage, towers: TownTower[], tags: Record<string, HTMLElement | null>) {
  assets ??= Promise.all([fetch(base + "city.json").then((r) => r.json()), fetch(base + "city.bin").then((r) => r.arrayBuffer())]).then(([man, bin]) => ({ man, bin }));
  const { man, bin } = await assets;
  const eng = st.eng; eng.set_mode(4);
  const id: Record<string, number> = {}, mesh: Record<string, M3> = {};
  for (const m of man.meshes) { mesh[m.name] = m; id[m.name] = eng.add_mesh(new Uint8Array(bin, m.v0, m.nv * 24), new Uint32Array(bin, man.vbytes + m.i0, m.ni)); }
  const rainM = boxMesh(0.012, 0.012, 0.32, [0.85, 0.9, 1], 0.6), snowM = boxMesh(0.05, 0.05, 0.05, [1, 1, 1], 1.2);
  const rainId = eng.add_mesh(rainM.v, rainM.i), snowId = eng.add_mesh(snowM.v, snowM.i);
  // a failed run's mark over the worker's head: a red "!" (bar and dot), flat, glowing, with a white rim, turned to face the
  // camera so it reads as "!" from the high view (the owner, 2026-12-19: "Both"; "lift it higher and make it easier to see")
  const RED = [0.98, 0.1, 0.08], WHITE = [1, 1, 1];
  const failBarM = boxMesh(0.008, 0.03, 0.095, RED, 3.2), failDotM = boxMesh(0.008, 0.032, 0.032, RED, 3.2);
  const rimBarM = boxMesh(0.006, 0.044, 0.109, WHITE, 1.6), rimDotM = boxMesh(0.006, 0.046, 0.046, WHITE, 1.6);
  const failBar = eng.add_mesh(failBarM.v, failBarM.i), failDot = eng.add_mesh(failDotM.v, failDotM.i);
  const rimBar = eng.add_mesh(rimBarM.v, rimBarM.i), rimDot = eng.add_mesh(rimDotM.v, rimDotM.i);
  const MARK = { gap: 0.09, dot: 0.032, space: 0.018, bar: 0.095, tag: 0.03 };   // above the head: gap, dot, space, bar, then the tag
  // an opened lower floor's plate (cut_floor.py colours: floorwood #e9c193, dockgrass #a9d48a), square or round
  const slab = (round: boolean, rgb: number[], r: number) => { const m = slabMesh(round, rgb, r); return eng.add_mesh(m.v, m.i); };
  const woodSq = slab(false, [0xe9, 0xc1, 0x93], 0.7), woodRd = slab(true, [0xe9, 0xc1, 0x93], 0.7), grassSq = slab(false, [0xa9, 0xd4, 0x8a], 0.9);
  // the floor inside its house (topless cut, near walls low), loaded the first time a floor opens
  let cut: { man: CutMan; floor: ReturnType<typeof makeFloor> } | null = null, cutLoading = false, roles: RoleNow[] = [];
  let botTags: Record<string, HTMLElement | null> = {};
  const loadCut = async () => {
    if (cut || cutLoading) return; cutLoading = true;
    try {
      const [cm, cb] = await Promise.all([fetch(base + "cut.json").then((r) => r.json() as Promise<CutMan>), fetch(base + "cut.bin").then((r) => r.arrayBuffer())]);
      for (const m of cm.meshes) { mesh[m.name] = m as M3; id[m.name] = eng.add_mesh(new Uint8Array(cb, m.v0, m.nv * 24), new Uint32Array(cb, cm.vbytes + m.i0, m.ni)); }
      cut = { man: cm, floor: makeFloor(cm) }; cut.floor.set(roles); lampKey = "";
    } finally { cutLoading = false; }
  };
  // each house's own office and workers (the owner, 2026-12-18: "the office view need the inferior design different in
  // each kind of building, and the avatar need another kind of workers inside each type of building too ... more variant
  // to randomly display each time come into the office"): rooms/<style>-<v>.bin (the inside, variant v of 3) and
  // rooms/<style>-bots.bin (its 5 workers), loaded when the floor opens; a new variant at random on every visit
  const navOf: Record<string, Nav> = {}, spotsOf: Record<string, { desks: number[][]; rest: number[][]; ask: number[] }> = {};
  const roomPick: Record<string, number> = {}, roomFile: Record<string, Promise<void> | "ok"> = {};
  const loadRoom = (name: string) => {
    if (roomFile[name]) return roomFile[name] === "ok" ? Promise.resolve() : roomFile[name] as Promise<void>;
    const p = Promise.all([fetch(base + "rooms/" + name + ".json").then((r) => r.json()), fetch(base + "rooms/" + name + ".bin").then((r) => r.arrayBuffer())])
      .then(([rm, rb]) => { if (rm.nav) navOf[name] = rm.nav; if (rm.spots) spotsOf[name] = rm.spots; for (const m of rm.meshes) id[name + "|" + m.name] = eng.add_mesh(new Uint8Array(rb, m.v0, m.nv * 24), new Uint32Array(rb, rm.vbytes + m.i0, m.ni)); roomFile[name] = "ok"; })
      .catch(() => { delete roomFile[name]; });
    roomFile[name] = p; return p;
  };
  const pickRoom = (style: string) => { const was = roomPick[style]; let v = Math.floor(Math.random() * 3); if (v === was) v = (v + 1 + Math.floor(Math.random() * 2)) % 3;
    roomPick[style] = v; st.canvas.dataset.room = `${style}-${v}`; // read by the floor checks
    void loadRoom(`${style}-${v}`); void loadRoom(`${style}-bots`); };
  const R = man.rings;

  // ---- houses: each project on its slot of the ring (its own house where the city has it, else the next free slot) ----
  let T = towers;
  // Past the 9 ring houses the town grows (the owner, 2026-12-22: "E. Grown streets (recommended)", "A. Fixed (recommended)"):
  // the next project takes the next place on the grown streets (grow.ts), in the order the places were made, so every
  // project has a house, the town is the same on every open, and a new project never moves an older one.
  const G = man.grow;
  const slots = [...man.houses.map((h) => ({ x: h.x, y: h.y, style: h.id })), ...(G ? [] : man.extra_slots.map(([x, y]) => ({ x, y, style: "" })))];
  let grownN = 0;
  const place = () => {
    const used = new Set<number>(), at: { t: TownTower; style: string; x: number; y: number }[] = []; let g = 0;
    T.forEach((t, i) => { const s = styleOf(t.id, i), style = mesh["house:" + s] ? s : "core"; let k = slots.findIndex((q, j) => q.style === s && !used.has(j)); if (k < 0) k = slots.findIndex((_, j) => !used.has(j));
      if (k >= 0) { used.add(k); at.push({ t, style, x: slots[k].x, y: slots[k].y }); return; }
      const q = G?.slots[g]; if (!q) return; g++; at.push({ t, style, x: q[0], y: q[1] }); });
    grownN = g; return at;
  };
  let H = place();
  // the grown part: its streets and lots, how far the land outside the ring moves out (d), the map's half size
  const L = grownTown(G, grownN, R.outer, R.half), D = L.d, HALF = L.half, FK = HALF / R.half, Z = man.zones ?? {};
  const zx = (z: string) => (Z[z]?.[0] ?? 0) * D, zy = (z: string) => (Z[z]?.[1] ?? 0) * D;
  const hall: Hall | undefined = man.hall ? { ...man.hall, x: man.hall.x + zx("out:east"), door: [man.hall.door[0] + zx("out:east"), man.hall.door[1]], gate: [man.hall.gate[0] + zx("out:east"), man.hall.gate[1]] } : undefined;

  // ---- camera: target, turn (yaw), tilt (pitch), distance ----
  const hr = new Date().getHours();
  const view = { tx: 0, ty: 0, tz: 0.8, yaw: -Math.PI / 4, pitch: 0.7, dist: 30, to: -Math.PI / 4, spin: null as null | { from: number; to: number; t0: number },
    tod: (hr >= 6 && hr < 18 ? "noon" : "night") as Tod, wx: "clear" as Wx, aspect: VW / VH };
  // drag, pan and zoom move a goal; each frame eases the view to it, so mouse events that come out of step with the
  // frames never jerk the camera (the owner, 2026-12-18: "the town view got shuttering effect when drag and rotate")
  const goal = { tx: view.tx, ty: view.ty, yaw: view.yaw, pitch: view.pitch, dist: view.dist };
  const syncGoal = () => { goal.tx = view.tx; goal.ty = view.ty; goal.yaw = view.yaw; goal.pitch = view.pitch; goal.dist = view.dist; };
  let lastNow = 0;
  const HOME = { tx: 0, ty: 0, tz: 0.8, pitch: 0.7, dist: 30 }, WHOLE = { tx: 0, ty: 0, tz: 0, pitch: 0.9, dist: 58 * FK }, FAR = Math.max(400, 170 * FK);
  // levels in one world (the owner, 2026-12-18: "zoom in will match the style and no glitch for user to see"): the town,
  // the street in front of a house (its approved front stands on the page over it, "B. Approved front, live town behind"),
  // and the house's floor cut open ("B. Near walls low"); a move between them is one camera flight
  type Cam = { tx: number; ty: number; tz: number; yaw: number; pitch: number; dist: number };
  // the open floor: n of N (1 = ground); the top floor (n = N, or none given) is the prebuilt roof-off cut
  let focus: { kind: "town" | "street" | "cut"; id: string; n?: number; N?: number } = { kind: "town", id: "" };
  // line: the eye goes on one straight line at one heading, no turn (the owner, 2026-12-18: "I want the camera view zoom
  // directly into the building then the floor list will show up as the details, not rotate then zoom")
  let fly: { from: Cam; to: Cam; t0: number; ms: number; line: boolean } | null = null, flyU = 1, townCam: Cam | null = null;
  let landCb: ((kind: string, id: string) => void) | null = null, landT = 0;
  // the floor rows ride on the live 3D house (the owner's pick 2026-12-18: "A. The 3D house carries the floor rows"):
  // each style's body, where its floors sit (z0 to z1, its walls: a box hx x hy or round r); measured from build_styles.py.
  // core has real storeys: 13 to 2.036, then the setback (0.15 in) to 3.433, its top storey 0.45 tall for the office
  const BODY: Record<string, { z0: number; z1: number; hx: number; hy: number; round?: boolean; set?: [number, number] }> = {
    core: { z0: 0.03, z1: 3.433, hx: 1.71, hy: 1.71, set: [2.036, 0.15] }, hayaku: { z0: 0.06, z1: 0.9, hx: 1.05, hy: 1.05, round: true },
    choinao: { z0: 0.2, z1: 1.22, hx: 1.11, hy: 1.11 }, phetho: { z0: 0.06, z1: 0.88, hx: 1.31, hy: 1.31 }, doantau: { z0: 0.1, z1: 0.74, hx: 1.26, hy: 0.7 },
    toangtown: { z0: 0.05, z1: 0.78, hx: 1.36, hy: 1.36 }, falling: { z0: 0.12, z1: 0.98, hx: 1.36, hy: 1.36 }, kpi: { z0: 0.2, z1: 0.92, hx: 1.11, hy: 1.06 },
    ivss: { z0: 0.5, z1: 1.98, hx: 0.32, hy: 0.32, round: true } };
  // a lower floor opened in place (the owner, 2026-12-18: "when click the list on which floor will need to open the office
  // in that floor", picked "A. Cut at the picked floor"): the house as the town draws it, all above floor n's band cut off
  // in the shader (the same bands the floor rows' leaders point at), the two walls nearest the camera cut low; the floor
  // plate on the band's floor; the office at the scale that fits the band's walls (cut_floor.py: half size 1.13, wall 0.07). The top floor keeps the prebuilt cut (roof off, known parts whole).
  type Open = { top: boolean; zf: number; k: number; rx: number; ry: number; z0?: number; z1?: number; low?: number; hx?: number; hy?: number; round?: boolean };
  const LOTZ = 0.03; // the lot plinth under every house (ring_preview lot_house): a ground floor stands on it, not under it
  const openOf = (h: { t: TownTower; style: string }): Open => {
    const top = (): Open => { const st = cut && cut.man.floor[h.style] !== undefined ? h.style : "core", [k, rx, ry] = cut?.man.room?.[st] ?? [1, 0, 0];
      return { top: true, zf: cut?.man.floor[st] ?? (BODY[h.style] ?? BODY.core).z1 * 0.9, k, rx, ry }; };
    const n = focus.id === h.t.id ? focus.n : undefined, N = focus.N ?? 0;
    if (!n || !N || n >= N) return top();
    const b = BODY[h.style] ?? BODY.core, z0 = b.z0 + (b.z1 - b.z0) * (n - 1) / N, z1 = b.z0 + (b.z1 - b.z0) * n / N, zm = (z0 + z1) / 2;
    const ins = b.set && zm > b.set[0] ? b.set[1] : 0, hx = b.hx - ins - 0.07, hy = b.hy - ins - 0.07;
    // the office fills the floor's walls like the top floor's (at most its scale 1): nothing stands above the cut, so a short
    // storey (core: 21 bands of 0.16) never shrinks it (the owner, 2026-12-18: "display the office with full size")
    const k = Math.round(Math.min(1, (Math.min(hx, hy) - 0.03) / (1.13 * (b.round ? 1.33 : 1))) * 1000) / 1000;
    return { top: false, zf: Math.max(z0, LOTZ) + 0.015, k, rx: 0, ry: 0, z0, z1, low: z0 + Math.min(0.2, 0.25 * (z1 - z0)), hx, hy, round: b.round };
  };
  const camNow = (): Cam => ({ tx: view.tx, ty: view.ty, tz: view.tz, yaw: view.yaw, pitch: view.pitch, dist: view.dist });
  const flyTo = (to: Cam, ms = 900, line = false) => { const from = camNow(); const d = ((to.yaw - from.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    fly = { from, to: { ...to, yaw: from.yaw + d }, t0: performance.now(), ms, line }; flyU = 0; landT = 0; view.spin = null; };
  const offOf = (c: Cam): V3 => [c.dist * Math.cos(c.pitch) * Math.cos(c.yaw), c.dist * Math.cos(c.pitch) * Math.sin(c.yaw), c.dist * Math.sin(c.pitch)];
  const eyeOf = (): V3 => [view.tx + view.dist * Math.cos(view.pitch) * Math.cos(view.yaw), view.ty + view.dist * Math.cos(view.pitch) * Math.sin(view.yaw), view.tz + view.dist * Math.sin(view.pitch)];
  let VP: number[] = [];
  const proj = (p: V3) => { const c = xf(VP, [...p, 1]); return c[3] <= 0.01 ? null : [(c[0] / c[3] * 0.5 + 0.5) * VW, (0.5 - c[1] / c[3] * 0.5) * VH]; };
  /** the ray under a point of the view (1280 x 720 units) */
  const ray = (vx: number, vy: number) => {
    const e = eyeOf(), f = norm(sub([view.tx, view.ty, view.tz], e)), r = norm(cross(f, [0, 0, 1])), u = cross(r, f), t = Math.tan(FOV / 2);
    const nx = (vx / VW) * 2 - 1, ny = 1 - (vy / VH) * 2;
    return { o: e, d: norm([f[0] + r[0] * nx * t * view.aspect + u[0] * ny * t, f[1] + r[1] * nx * t * view.aspect + u[1] * ny * t, f[2] + r[2] * nx * t * view.aspect + u[2] * ny * t] as V3) };
  };
  const ground = (vx: number, vy: number): V3 | null => { const { o, d } = ray(vx, vy); if (d[2] > -1e-3) return null; const s = -o[2] / d[2]; return [o[0] + d[0] * s, o[1] + d[1] * s, 0]; };
  // a box narrower than 16 : 9 (a phone, a tall column) backs the camera off so the town keeps its width (capped at 2.4x)
  const wide = () => { const c = st.canvas, a = c.clientWidth && c.clientHeight ? c.clientWidth / c.clientHeight : VW / VH; return Math.min(2.4, Math.max(1, VW / VH / a)); };
  const clampCam = (c: { tx: number; ty: number; pitch: number; dist: number }) => {
    if (focus.kind === "cut") { c.pitch = Math.max(0.35, Math.min(1.5, c.pitch)); c.dist = Math.max(1.2, Math.min(12 * wide(), c.dist)); return; }
    if (focus.kind === "street") return;
    c.pitch = Math.max(0.14, Math.min(1.53, c.pitch)); c.dist = Math.max(7, Math.min(Math.max(115, 64 * FK) * wide(), c.dist));
    const lim = HALF; c.tx = Math.max(-lim, Math.min(lim, c.tx)); c.ty = Math.max(-lim, Math.min(lim, c.ty)); };
  const clampView = () => clampCam(view), clampGoal = () => clampCam(goal);

  // ---- light: noon and night ----
  const SUN = norm([-0.656, -0.349, 0.669]);
  const lights = () => {
    const out: number[] = [];
    if (view.tod !== "night") return out;
    man.lights.forEach((l, i) => { const c = hex(l[4]), z = man.light_zone?.[i] ?? ""; out.push(l[0] + zx(z), l[1] + zy(z), l[2], Math.min(6, 1.0 + Math.sqrt(l[3]) * 0.4), c[0], c[1], c[2], Math.min(1.1, 0.3 + l[3] / 250)); });
    H.forEach((h) => { if (h.t.floors.some((f) => f.working > 0)) out.push(h.x, h.y, 1.4, 3.5, 1, 0.72, 0.38, 0.5); });
    // the grown streets' lamps (the same lamp as the ring's), after the old town's lights: past 64 lights they go first
    if (G) { const [lz, le, lc] = G.lamp, c = hex(lc); for (const p of L.lamps) out.push(p.x, p.y, lz, Math.min(6, 1.0 + Math.sqrt(le) * 0.4), c[0], c[1], c[2], Math.min(1.1, 0.3 + le / 250)); }
    // the open floor's own ceiling lamps, first so they always fit
    const ch = cut && focus.kind === "cut" ? H.find((h) => h.t.id === focus.id) : undefined;
    if (ch && cut) { const { zf, k, rx, ry } = openOf(ch);
      for (const [dx, dy] of [[-0.6, -0.45], [-0.6, 0.45], [0.15, 0], [0.95, 0]]) out.unshift(ch.x + rx + dx * k, ch.y + ry + dy * k, zf + 0.55 * k, 1.3 * k, 1, 0.86, 0.66, 0.9); }
    return out.slice(0, 64 * 8);
  };
  // the camera block for the engine (mesh.wgsl U), one buffer for the whole run: 56 floats of camera and sun, 64 lamps,
  // then the lamp grid (32 x 32 cells over the town, each with the lamps whose reach touches it, at most 8, as bytes)
  const LAMP0 = 56, GRID0 = LAMP0 + 512, CELL0 = GRID0 + 4, GN = 32, CAM = new Float32Array(CELL0 + GN * GN * 2), CAMU = new Uint32Array(CAM.buffer);
  let lampKey = "", lampN = 0, lampDrop = 0;
  const lampGrid = () => {
    const key = view.tod + focus.kind + focus.id + ":" + (focus.n ?? "") + (cut ? 1 : 0) + H.map((h) => (h.t.floors.some((f) => f.working > 0) ? 1 : 0)).join("");
    if (key === lampKey) return; lampKey = key;
    const L = lights(); lampN = L.length / 8; CAM.fill(0, LAMP0, GRID0); CAM.set(L, LAMP0);
    const x0 = -HALF - 1, cs = (2 * HALF + 2) / GN; CAM[GRID0] = x0; CAM[GRID0 + 1] = x0; CAM[GRID0 + 2] = cs; CAM[GRID0 + 3] = GN;
    CAMU.fill(0xffffffff, CELL0); lampDrop = 0;
    for (let cy = 0; cy < GN; cy++) for (let cx = 0; cx < GN; cx++) {
      const bx = x0 + cx * cs, by = x0 + cy * cs, near: [number, number][] = [];
      for (let k = 0; k < lampN; k++) { const lx = L[k * 8], ly = L[k * 8 + 1], r = L[k * 8 + 3];
        const dx = Math.max(bx - lx, 0, lx - bx - cs), dy = Math.max(by - ly, 0, ly - by - cs); if (dx * dx + dy * dy < r * r) near.push([k, L[k * 8 + 7]]); }
      // more than 8 in one cell: keep the 8 brightest (counted in lampDrop, 0 on the city v3 layout)
      if (near.length > 8) { lampDrop++; near.sort((a, b) => b[1] - a[1]); near.length = 8; }
      near.forEach(([k], j) => { const w = CELL0 + (cy * GN + cx) * 2 + (j >> 2), sh = (j & 3) * 8; CAMU[w] = (CAMU[w] & ~(255 << sh)) | (k << sh); });
    }
  };
  // the sun's shadow map covers the whole map: it widens with a grown town
  const shadowVP = (() => { const c: V3 = [0, 0, 0], e: V3 = [SUN[0] * 60 * FK, SUN[1] * 60 * FK, SUN[2] * 60 * FK]; return mul(ortho(27 * FK, 1, 130 * FK), look(e, c, [0, 0, 1])); })();

  // ---- what moves ----
  const fr = (v: number) => v - Math.floor(v);
  const cars = man.cars.map((c, k) => {
    const r = Math.hypot(c.x, c.y), th = Math.atan2(c.y, c.x), kind = Math.abs(r - (R.outer + 0.4)) < 0.5 ? "outer" : Math.abs(r - (R.inner - 0.4)) < 0.5 ? "inner" : "ave";
    return { ...c, r, th, kind, mesh: id[`car:${c.col}:${c.bus ? 1 : 0}`], sp: (c.bus ? 0.9 : 1.4) * (0.8 + 0.4 * fr(Math.sin(k * 7.3) * 99)), ph: k * 1.7 };
  });
  const robots = man.robots.map((p, k) => ({ x: p[0], y: p[1], ph: k * 2.1, r: 0.25 + 0.2 * fr(Math.sin(k * 3.1) * 77) }));
  // sessions with no plan (freeWalk.ts): the live ones walk the sidewalks as people (the Company tower's own family,
  // loaded the first time one walks), an ended one walks into the Free work hall (the owner, 2026-12-19)
  const walk = hall ? makeWalk(avenuesOf(man.houses), hall, chainsOf(L.segs)) : null, WK = 0.9, LOOKS = ["PO", "Leader", "Dev", "DBA", "QA"];
  let freeTags: Record<string, HTMLElement | null> = {}, hallTag: HTMLElement | null = null, freeLive = 0;
  // instances: one growing buffer, written in place each frame
  let IB = new Float32Array(INST * 1024), iN = 0;
  const drops = Array.from({ length: 700 }, (_, i) => ({ x: fr(Math.sin(i * 12.9898) * 43758.5) * 2 - 1, y: fr(Math.sin(i * 78.233) * 24634.6) * 2 - 1, z: fr(Math.sin(i * 3.7) * 9173.1), s: 0.7 + fr(Math.sin(i * 1.3) * 5531.7) * 0.6 }));

  const carsByMesh = [...cars].sort((a, b) => a.mesh - b.mesh);
  // ---- the grown town's still parts, made once: [mesh, 16 matrix floats] each (stretched unit blocks and prototypes from
  // the same builders as the old town). More ground round the old square, the four roads out and the river carried on to
  // the new edge, the streets (walk, road, centre dashes, a round joint at each end), the lots, lamps, and green ----
  const grownList: number[] = []; let greenN = 0;
  const add = (m: number | undefined, M: number[]) => { if (m !== undefined) grownList.push(m, ...M); };
  if (D > 0 && id["u:grass"] !== undefined) {
    const H0 = R.half, w = HALF - H0;
    for (const [cx, cy, sx, sy] of [[-(H0 + HALF) / 2, 0, w, 2 * HALF], [(H0 + HALF) / 2, 0, w, 2 * HALF], [0, -(H0 + HALF) / 2, 2 * H0, w], [0, (H0 + HALF) / 2, 2 * H0, w]]) add(id["u:grass"], trsS(cx, cy, -0.3, 0, sx, sy, 0.3));
    for (let a = 0; a < 4; a++) { const ang = a * Math.PI / 2, r = (H0 + 0.6 + HALF + 0.6) / 2, len = HALF - H0; // the baked roads out end at half + 0.6
      add(id["u:walk"], trsS(Math.cos(ang) * r, Math.sin(ang) * r, 0, ang, len, 1.12, 0.008)); add(id["u:road"], trsS(Math.cos(ang) * r, Math.sin(ang) * r, 0, ang, len, 0.8, 0.01)); }
    for (const sg of [-1, 1]) { add(id["u:bank"], trsS(-HALF + 1.95, sg * (H0 + HALF) / 2, 0, 0, 3.9, w, 0.012)); add(id["u:water"], trsS(-HALF + 1.7, sg * (H0 + HALF) / 2, 0, 0, 3.4, w, 0.03)); }
    const walkRd = slab(true, [0xe6, 0xd9, 0xc4], 0.85), roadRd = slab(true, [0x8f, 0x85, 0x7b], 0.9);
    for (const s of L.segs) { const mx = (s.x0 + s.x1) / 2, my = (s.y0 + s.y1) / 2, ux = Math.cos(s.ang), uy = Math.sin(s.ang);
      add(id["u:walk"], trsS(mx, my, 0, s.ang, s.len, 1.12, 0.014)); add(id["u:road"], trsS(mx, my, 0, s.ang, s.len, 0.8, 0.016));
      add(walkRd, trsS(s.x1, s.y1, 0, 0, 0.56, 0.56, 0.014)); add(roadRd, trsS(s.x1, s.y1, 0, 0, 0.4, 0.4, 0.016));
      for (let k = 0; k < Math.floor(s.len / 0.45); k++) { const q = 0.2 + k * 0.45; add(id["u:line"], trsS(s.x0 + ux * q, s.y0 + uy * q, 0, s.ang, 0.22, 0.04, 0.018)); } }
    const lot = G?.lot ?? 1.75;
    for (const p of L.lots) add(id["u:lot"], trsS(p.x, p.y, 0, 0, 2 * lot, 2 * lot, 0.02));
    for (const p of L.lamps) add(id.lamp, trs(p.x, p.y, 0));
    // where no tree may stand: the river, the rides, the park, the fields, the playground, the meadow benches, the hall
    const bx = (z: string, x0: number, y0: number, x1: number, y1: number) => [x0 + zx(z), y0 + zy(z), x1 + zx(z), y1 + zy(z)];
    const busy = [[-HALF - 1, -HALF - 1, -HALF + 4.4, HALF + 1], bx("out:fun", 9.3, 9.6, 99, 99), bx("out:park", -16.2, -18.8, -8.6, -9.2), bx("out:sport", 9.4, -16.2, 16.2, -11.6),
      bx("out:play", -3.6, 15.2, 1.9, 99), bx("out:east", 15.2, -4.6, 17.2, -1.1), ...(hall ? [[hall.x - hall.lot - 0.6, hall.y - hall.lot - 1.2, hall.x + hall.lot + 0.6, hall.y + hall.lot + 0.6]] : [])];
    const TREES = ["tree:0:0", "tree:0:1", "tree:0:2", "tree:1:0", "tree:2:0", "tree:2:1", "tree:2:2"];
    for (const g of greenOf(L, R.outer, busy, lot)) { greenN++;
      if (g.kind === "tree") add(id[TREES[g.v % TREES.length]], trs(g.x, g.y, 0, 0, 0, g.s)); else add(id[g.kind], trs(g.x, g.y, 0)); }
  }
  const grownI = new Float32Array(grownList);
  const carIds = Object.keys(id).filter((k) => k.startsWith("car:")).sort(), busIds = carIds.filter((k) => k.endsWith(":1")), autoIds = carIds.filter((k) => k.endsWith(":0"));
  const segCars = L.segs.map((s, k) => ({ s, k })).filter(({ s, k }) => k % 2 === 0 && s.len > 2 && carIds.length > 0).map(({ s, k }) => { const bus = k % 7 === 3 && busIds.length > 0, ids = bus ? busIds : autoIds.length ? autoIds : carIds;
    return { s, mesh: id[ids[k % ids.length]], sp: (bus ? 0.9 : 1.4) * (0.8 + 0.4 * fr(Math.sin(k * 5.1) * 99)), ph: k * 1.3 }; });
  const SUNC_N = [0.30, 0.36, 0.55, 0.55], SUNC_D = [1.25, 1.14, 0.98, 1], SKY_N = [0.07, 0.085, 0.16, 1], SKY_D = [0.48, 0.52, 0.6, 1];
  const GND_N = [0.02, 0.025, 0.045, 0.004], GND_D = [0.26, 0.24, 0.2, 0.0015], FOG_N = [0.012, 0.016, 0.035], FOG_D = [0.82, 0.71, 0.53];
  // cutAt > 0: the engine drops all above it; low > 0: the walls nearest the camera are cut there (mesh.wgsl clipped)
  const put = (m: number | undefined, M: number[], glow = 0, ph = 0, tr = 1, tg = 1, tb = 1, cutAt = 0, low = 0) => { if (m === undefined) return;
      if ((iN + 1) * INST > IB.length) { const nb = new Float32Array(IB.length * 2); nb.set(IB); IB = nb; }
      const o = iN * INST; IB[o] = m; for (let j = 0; j < 16; j++) IB[o + 1 + j] = M[j]; IB[o + 17] = tr; IB[o + 18] = tg; IB[o + 19] = tb; IB[o + 20] = low;
      IB[o + 21] = glow; IB[o + 22] = ph; IB[o + 23] = cutAt; iN++; };
  const tagSize = new WeakMap<HTMLElement, number[]>(); let fno = 0;
  let raf = 0, alive = true;
  const frame = (now: number) => {
    if (!alive) return;
    const t = now / 1000;
    if (fly) { const u = Math.min(1, (now - fly.t0) / fly.ms), k = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2, f = fly.from, g = fly.to;
      view.tx = f.tx + (g.tx - f.tx) * k; view.ty = f.ty + (g.ty - f.ty) * k; view.tz = f.tz + (g.tz - f.tz) * k;
      if (fly.line) { // eye and target each on a straight line; both ends share the heading, so the view never turns
        const a = offOf(f), b = offOf(g), o = [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k], r = Math.hypot(o[0], o[1]);
        view.yaw = f.yaw + (g.yaw - f.yaw) * k; view.pitch = Math.atan2(o[2], r); view.dist = Math.hypot(r, o[2]); }
      else { view.yaw = f.yaw + (g.yaw - f.yaw) * k; view.pitch = f.pitch + (g.pitch - f.pitch) * k; view.dist = f.dist * Math.pow(g.dist / f.dist, k); }
      flyU = u; if (u >= 1) { fly = null; landT = now; landCb?.(focus.kind, focus.id); } }
    if (view.spin) { const u = Math.min(1, (now - view.spin.t0) / 450), e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2; view.yaw = view.spin.from + (view.spin.to - view.spin.from) * e; if (u >= 1) { view.yaw = view.spin.to; view.spin = null; } }
    const dt = lastNow ? Math.min(100, now - lastNow) : 16; lastNow = now;
    if (fly || view.spin) syncGoal();
    else { const a = 1 - Math.exp(-dt / 70); // 70 ms time constant: the view follows the hand, without the steps
      view.tx += (goal.tx - view.tx) * a; view.ty += (goal.ty - view.ty) * a; view.yaw += (goal.yaw - view.yaw) * a; view.pitch += (goal.pitch - view.pitch) * a;
      view.dist *= Math.pow(goal.dist / view.dist, a); }
    // the canvas draws at the screen's own pixels (the town is sharp at any size)
    const cv = st.canvas, dpr = Math.min(2, window.devicePixelRatio || 1);
    const W = Math.max(64, Math.min(2560, Math.round(cv.clientWidth * dpr))), Hh = Math.max(36, Math.min(1440, Math.round(cv.clientHeight * dpr)));
    if (cv.width !== W || cv.height !== Hh) { cv.width = W; cv.height = Hh; }
    view.aspect = W / Hh;
    const e = eyeOf();
    // the near plane follows the camera's height over the town's top (rain tops out at 14): the street layers sit 2 mm apart
    // (walk 0.008, road 0.010, avenue 0.014 to 0.018), and with near fixed at 0.3 the depth steps at 100 units grew past
    // 2 mm, so from high up the roads fought the grass and flickered (the owner, 2026-12-18: "the town view got shuttering
    // and broken frame when the view goes higher and when view from top then all the street is broken"). Nothing sits
    // between the eye and that top, and half the height keeps the near plane clear of the frame's corners.
    VP = mul(persp(FOV, view.aspect, Math.max(0.3, (e[2] - 15) * 0.5), FAR), look(e, [view.tx, view.ty, view.tz]));
    const night = view.tod === "night" ? 1 : 0;
    lampGrid();
    CAM.set(VP, 0); CAM.set(shadowVP, 16); CAM.set(e, 32); CAM[35] = t; CAM.set(SUN, 36); CAM[39] = night;
    CAM.set(night ? SUNC_N : SUNC_D, 40); CAM.set(night ? SKY_N : SKY_D, 44); CAM.set(night ? GND_N : GND_D, 48);
    CAM.set(night ? FOG_N : FOG_D, 52); CAM[55] = lampN;
    eng.set_cam3(CAM);
    // instances, grouped by mesh
    iN = 0;

    const ID = trs(0, 0, 0);
    put(id.static, ID);
    // the land outside the ring, each piece moved out with the grown town; the loose trees only while nothing has grown
    for (const z in Z) put(id[z], trs(zx(z), zy(z), 0));
    if (D === 0) put(id.scatter, trs(0, 0, 0));
    for (let k = 0; k < grownI.length; k += 17) put(grownI[k], grownI.subarray(k + 1, k + 17) as unknown as number[]);
    let botAt: { role: string; x: number; y: number; z: number }[] = [];
    H.forEach((h, k) => {
      if (focus.id === h.t.id && focus.kind === "cut" && cut) { botAt = drawCut(h, t, e); return; }
      const at = h.t.floors.reduce((a, f) => a + f.working, 0); put(id["house:" + h.style], trs(h.x, h.y, 0), at ? 1 : 0, k * 1.3); });
    const fx = man.ferris[0] + zx("out:fun"), fy = man.ferris[1] + zy("out:fun"), fz = man.ferris[2], fa = t * 0.12;
    put(id.ferris, trs(fx, fy, fz, 0, fa));
    for (const c of man.cabins) { const dx = c.x - man.ferris[0], dz = c.z - fz, x = dx * Math.cos(fa) + dz * Math.sin(fa), z = -dx * Math.sin(fa) + dz * Math.cos(fa); put(id["cabin:" + c.col], trs(fx + x, c.y + zy("out:fun"), fz + z)); }
    put(id.carousel, trs(man.carousel[0] + zx("out:fun"), man.carousel[1] + zy("out:fun"), 0, t * 0.6));
    put(id.globe, trs(0, 0, 2.2, t * 0.15));
    for (let k = 0; k < 3; k++) put(id["orbit" + k], trs(0, 0, 2.2, t * (0.25 + 0.12 * k) * (k % 2 ? -1 : 1)));
    // cars by mesh (sorted once, below)
    for (const c of carsByMesh) {
      if (c.kind === "ave") { const L0 = R.inner + 0.7, L1 = R.outer - 0.7, s = fr((t * c.sp / (L1 - L0) + c.ph) / 2) * 2, out = s < 1, d = L0 + (out ? s : 2 - s) * (L1 - L0);
        const lane = out ? 0.2 : -0.2, nx = -Math.sin(c.th), ny = Math.cos(c.th);
        put(c.mesh, trs(Math.cos(c.th) * d + nx * lane, Math.sin(c.th) * d + ny * lane, 0, c.th + (out ? 0 : Math.PI))); }
      else { const th = c.th - t * c.sp / c.r; put(c.mesh, trs(Math.cos(th) * c.r, Math.sin(th) * c.r, 0, th - Math.PI / 2)); }
    }
    for (const r of robots) { const a = t * 0.5 + r.ph, x = r.x + Math.cos(a) * r.r, y = r.y + Math.sin(a) * r.r; put(id.robot, trs(x, y, 0.04 + 0.04 * Math.sin(t * 3 + r.ph), a + Math.PI / 2 + Math.PI / 4)); }
    // cars on the grown streets: each drives its street to the end and back, on its own side
    for (const c of segCars) { const s = c.s, u = fr((t * c.sp / (s.len - 1) + c.ph) / 2) * 2, out = u < 1, dd = 0.5 + (out ? u : 2 - u) * (s.len - 1), lane = out ? -0.2 : 0.2;
      put(c.mesh, trs(s.x0 + Math.cos(s.ang) * dd - Math.sin(s.ang) * lane, s.y0 + Math.sin(s.ang) * dd + Math.cos(s.ang) * lane, 0, s.ang + (out ? 0 : Math.PI))); }
    if (hall) put(id.hall, trs(hall.x, hall.y, 0));
    const walkAt: { id: string; x: number; y: number; z: number }[] = [];
    if (walk) { const ws = walk.tick(dt / 1000);
      if (ws.length && roomFile["core-bots"] !== "ok") void loadRoom("core-bots");
      ws.forEach((w, i) => { if (roomFile["core-bots"] !== "ok") return;
        person("core-bots|", LOOKS[w.look], w.x, w.y, 0.012, WK, w.face, poseOf("move", t, w.walked / WK, i));
        walkAt.push({ id: w.id, x: w.x, y: w.y, z: 0.012 + WK * (RIG.height + 0.04) }); }); }
    if (view.wx !== "clear") {
      // drops keep their size on screen: a close view (a floor, a street) gets smaller drops in a smaller box round the camera
      const snow = view.wx === "snow", span = Math.min(26, view.dist * 0.7), ds = Math.max(0.12, Math.min(1, view.dist / 30)), zt = 14 * Math.max(0.3, ds);
      for (const d of drops) { const z = fr(d.z - t * (snow ? 0.06 : 0.9) * d.s / Math.max(0.3, ds)) * zt; const sw = snow ? Math.sin(t + d.x * 9) * 0.4 * ds : 0;
        put(snow ? snowId : rainId, trs(view.tx + d.x * span + sw, view.ty + d.y * span, z, 0, 0, ds)); }
    }
    eng.set_inst3(IB.subarray(0, iN * INST));
    eng.frame(now, W, Hh);
    // name tags above each house; a tag never sits on another (the owner's label rule, 2026-12-16: "invent the new way for
    // the lanel display"): nearer and busier houses keep their place, the others step up above them, with a thin leader
    fno++; const cw = cv.clientWidth || 1, chh = cv.clientHeight || 1, placed: number[][] = [];
    const order = H.map((h) => { const m = mesh["house:" + h.style]; const top = proj([h.x, h.y, (m?.hi[2] ?? 2) + 0.5]), foot = proj([h.x, h.y, (m?.hi[2] ?? 2)]);
      const busy = h.t.floors.reduce((a, f) => a + f.waits * 10 + f.working, 0), d = Math.hypot(h.x - e[0], h.y - e[1]); return { h, top, foot, key: -busy * 100 + d }; }).sort((a, b) => a.key - b.key);
    for (const o of order) {
      const el = tags[o.h.t.id]; if (!el) continue; const p = o.top;
      if (focus.kind !== "town") { el.style.visibility = "hidden"; continue; }
      if (!p || p[0] < -50 || p[0] > VW + 50 || p[1] < -50 || p[1] > VH + 50) { el.style.visibility = "hidden"; continue; }
      // tag sizes are read from the page twice a second, not every frame (each read forces a layout)
      let sz = tagSize.get(el); if (!sz || fno - sz[2] > 30) { sz = [el.offsetWidth, el.offsetHeight, fno]; tagSize.set(el, sz); }
      const w = sz[0] / cw * VW, hh = sz[1] / chh * VH; let y = p[1];
      for (let k = 0; k < 12 + H.length; k++) { const r = [p[0] - w / 2 - 3, y - hh - 2, p[0] + w / 2 + 3, y + 2]; const hit = placed.find((q) => r[0] < q[2] && q[0] < r[2] && r[1] < q[3] && q[1] < r[3]); if (!hit) break; y = hit[1] - 2; }
      placed.push([p[0] - w / 2 - 3, y - hh - 2, p[0] + w / 2 + 3, y + 2]);
      el.style.visibility = ""; el.style.left = (p[0] / 12.8) + "%"; el.style.top = (y / 7.2) + "%";
      const lift = p[1] - y; el.style.setProperty("--lead", lift > 1 ? (lift / VH * chh) + "px" : "0px");
    }
    // the walkers' tags and the hall's, in the town only; placed after the houses', never on one of them
    const ftags: { el: HTMLElement | null; p: number[] | null }[] = walkAt.map((w) => ({ el: freeTags[w.id], p: proj([w.x, w.y, w.z]) }));
    for (const [sid, el] of Object.entries(freeTags)) if (el && !walkAt.some((w) => w.id === sid)) el.style.visibility = "hidden";
    if (hall) ftags.unshift({ el: hallTag, p: proj([hall.x, hall.y, (mesh.hall?.hi[2] ?? 1) + 0.35]) });
    for (const { el, p } of ftags) {
      if (!el) continue;
      if (focus.kind !== "town" || !p || p[0] < -50 || p[0] > VW + 50 || p[1] < -50 || p[1] > VH + 50) { el.style.visibility = "hidden"; continue; }
      let sz = tagSize.get(el); if (!sz || fno - sz[2] > 30) { sz = [el.offsetWidth, el.offsetHeight, fno]; tagSize.set(el, sz); }
      const w = sz[0] / cw * VW, hh = sz[1] / chh * VH; let y = p[1];
      for (let k = 0; k < 12 + H.length; k++) { const r = [p[0] - w / 2 - 3, y - hh - 2, p[0] + w / 2 + 3, y + 2]; const hit = placed.find((q) => r[0] < q[2] && q[0] < r[2] && r[1] < q[3] && q[1] < r[3]); if (!hit) break; y = hit[1] - 2; }
      placed.push([p[0] - w / 2 - 3, y - hh - 2, p[0] + w / 2 + 3, y + 2]);
      el.style.visibility = ""; el.style.left = (p[0] / 12.8) + "%"; el.style.top = (y / 7.2) + "%";
      const lift = p[1] - y; el.style.setProperty("--lead", lift > 1 ? (lift / VH * chh) + "px" : "0px");
    }
    // the robots' role tags on the floor, above each head
    // workers walk free now (2026-12-19), so two can stand close: a tag that meets another is lifted above it, with a
    // lead line down to its head, never on top of another (nearest worker first)
    const btags = Object.entries(botTags).map(([role, el]) => { const b = botAt.find((x) => x.role === role); return { el, p: b ? proj([b.x, b.y, b.z]) : null }; })
      .sort((a, b) => (b.p ? b.p[1] : 0) - (a.p ? a.p[1] : 0));
    const bplaced: number[][] = [];
    for (const { el, p } of btags) {
      if (!el) continue;
      if (!p || flyU < 0.7) { el.style.visibility = "hidden"; continue; }
      let sz = tagSize.get(el); if (!sz || fno - sz[2] > 30) { sz = [el.offsetWidth, el.offsetHeight, fno]; tagSize.set(el, sz); }
      const w = sz[0] / cw * VW, hh = sz[1] / chh * VH; let y = p[1];
      for (let k = 0; k < 12; k++) { const r = [p[0] - w / 2 - 3, y - hh - 2, p[0] + w / 2 + 3, y + 2]; const hit = bplaced.find((q) => r[0] < q[2] && q[0] < r[2] && r[1] < q[3] && q[1] < r[3]); if (!hit) break; y = hit[1] - 2; }
      bplaced.push([p[0] - w / 2 - 3, y - hh - 2, p[0] + w / 2 + 3, y + 2]);
      el.style.visibility = ""; el.style.left = (p[0] / 12.8) + "%"; el.style.top = (y / 7.2) + "%";
      const lift = p[1] - y; el.style.setProperty("--lead", lift > 1 ? (lift / VH * chh) + "px" : "0px");
    }
    raf = requestAnimationFrame(frame);
  };
  /** a person (themed.py, 9 rigid parts on one skeleton): body, then each limb at its joint; a joint's place follows its
   *  parent part's swing. prefix: the family's file ("<style>-bots|"), at (x, y) standing on zf, scale k, facing face */
  const person = (prefix: string, role: string, x: number, y: number, zf: number, k: number, face: number, P: ReturnType<typeof poseOf>) => {
    const c = Math.cos(face), s = Math.sin(face), dz = P.dz, w = prefix + "w:" + role + ":";
    const at3 = (lx: number, ly: number, lz: number): V3 => [x + k * (c * lx - s * ly), y + k * (s * lx + c * ly), zf + k * lz];
    put(id[w + "body"], trs(x, y, zf + k * dz, face, 0, k));
    for (const [sd, sg, n] of [["L", 1, 0], ["R", -1, 1]] as const) {
      const [sx, sy, sz] = RIG.sh, ps = at3(sx, sg * sy, sz + dz); put(id[w + "ua" + sd], trs(ps[0], ps[1], ps[2], face, P.ua[n], k));
      const pe = at3(sx - RIG.ua * Math.sin(P.ua[n]), sg * sy, sz + dz - RIG.ua * Math.cos(P.ua[n])); put(id[w + "fa" + sd], trs(pe[0], pe[1], pe[2], face, P.fa[n], k));
      const [hx, hy, hz] = RIG.hip, ph = at3(hx, sg * hy, hz + dz); put(id[w + "th" + sd], trs(ph[0], ph[1], ph[2], face, P.th[n], k));
      const pk = at3(hx - RIG.th * Math.sin(P.th[n]), sg * hy, hz + dz - RIG.th * Math.cos(P.th[n])); put(id[w + "sh" + sd], trs(pk[0], pk[1], pk[2], face, P.sh[n], k));
    }
  };
  /** the house's floor cut open: its lower storeys, its walls (the two nearest the camera cut low), the office inside */
  const SIDE: [string, number, number][] = [["S", 0, -1], ["E", 1, 0], ["N", 0, 1], ["W", -1, 0]];
  const drawCut = (h: { t: TownTower; x: number; y: number; style: string }, t: number, e: V3) => {
    const c = cut!, st = c.man.floor[h.style] !== undefined ? h.style : "core", M = c.man, O = openOf(h), { zf, k } = O;
    const ox = h.x + O.rx, oy = h.y + O.ry;
    const rv = `${st}-${roomPick[st] ?? 0}|`, rb = `${st}-bots|`;
    if (O.top) {
      // the whole house as the town draws it, its roof off and its top floor open (cut_floor.py): below the floor, then the
      // top floor's own walls; the office set on the floor at the scale (k) that fits inside those walls and under the roof
      if (id["cutbase:" + st] !== undefined) put(id["cutbase:" + st], trs(h.x, h.y, 0)); // a house whose top floor is its ground floor has none
      const ex = e[0] - ox, ey = e[1] - oy, el = Math.hypot(ex, ey) || 1;
      for (const [sd, nx, ny] of SIDE) put(id[`cutwall:${st}:${sd}:${(nx * ex + ny * ey) / el > 0.3 ? "low" : "full"}`], trs(h.x, h.y, 0));
      if (id[rv + "plate"] !== undefined) put(id[rv + "plate"], trs(h.x, h.y, 0)); // the floor in the house's own shape and theme
    } else {
      // a lower floor: the town's own house, all above the band cut off, the near walls low; the plate on the band's floor
      // in the house's shape, the charging corner in grass under the docks
      put(id["house:" + h.style], trs(h.x, h.y, 0), 0, 0, 1, 1, 1, O.z1!, O.low!);
      put(O.round ? woodRd : woodSq, trsS(h.x, h.y, Math.max(O.z0!, LOTZ), 0, O.hx!, O.hy!, 0.015));
    }
    if (id[rv + "cutin"] !== undefined) put(id[rv + "cutin"], trs(ox, oy, zf - 0.03 * k, 0, 0, k)); // this visit's inside (its house's own, interiors.py)
    c.floor.useNav(navOf[`${st}-${roomPick[st] ?? 0}`], spotsOf[`${st}-${roomPick[st] ?? 0}`]); // this visit's walk map and spots (no route lines, the owner 2026-12-19)
    const f = c.floor.tick(t);
    const at: { role: string; x: number; y: number; z: number }[] = [];
    f.bots.forEach((b, bi) => { const x = ox + k * b.x, y = oy + k * b.y, z = zf + k * b.lift;
      const wb = id[rb + "w:" + b.role + ":body"];
      if (wb !== undefined) {
        // a person: body, then each limb at its joint; a joint's place follows its parent part's swing
        const P = poseOf(b.state, t, b.walked, bi), dz = P.dz;
        person(rb, b.role, x, y, zf, k, b.face, P);
        let top = RIG.height + 0.04 + dz;
        if (b.failed) {
          // face the camera: up axis tilted away from it by the view pitch; a slow pulse in size
          const rz = view.yaw + Math.PI, ry = view.pitch, u: V3 = [Math.cos(rz) * Math.sin(ry), Math.sin(rz) * Math.sin(ry), Math.cos(ry)], bk: V3 = [Math.cos(rz) * Math.cos(ry), Math.sin(rz) * Math.cos(ry), -Math.sin(ry)];
          const sc = k * (1 + 0.1 * Math.sin(t * 4 + bi)), base = top + MARK.gap + 0.01 * Math.sin(t * 3 + bi), hz = zf + k * base;
          const at4 = (along: number, back: number): V3 => [x + u[0] * along * sc + bk[0] * back * k, y + u[1] * along * sc + bk[1] * back * k, hz + u[2] * along * sc + bk[2] * back * k];
          const dc = at4(MARK.dot / 2, 0), bc = at4(MARK.dot + MARK.space + MARK.bar / 2, 0), dr = at4(MARK.dot / 2, 0.008), br = at4(MARK.dot + MARK.space + MARK.bar / 2, 0.008);
          put(failDot, trs(dc[0], dc[1], dc[2], rz, ry, sc)); put(failBar, trs(bc[0], bc[1], bc[2], rz, ry, sc));
          put(rimDot, trs(dr[0], dr[1], dr[2], rz, ry, sc)); put(rimBar, trs(br[0], br[1], br[2], rz, ry, sc));
          const tp = at4(MARK.dot + MARK.space + MARK.bar + MARK.tag + 0.012, 0); at.push({ role: b.role, x: tp[0], y: tp[1], z: tp[2] }); return; }   // the tag stands on the mark's top, along its face
        at.push({ role: b.role, x, y, z: zf + k * top }); return;
      }
      const [r, g, bl] = c.floor.eye(b.role, b.failed);
      if (id[rb + "bot:" + b.role] !== undefined) { put(id[rb + "bot:" + b.role], trs(x, y, z, b.rz, 0, k)); put(id[rb + "boteye:" + b.role], trs(x, y, z, b.rz, 0, k), 0, 0, r * 1.6, g * 1.6, bl * 1.6); }
      at.push({ role: b.role, x, y, z: z + 0.42 * k }); });
    return at;
  };
  raf = requestAnimationFrame(frame);

  /** the street view of a house: all of it in the frame, right of the middle; the floor rows take the left */
  const streetCam = (h: { x: number; y: number; style: string }, yaw: number): Cam => {
    // the house stands right of the rows (desktop: rows take 40% of the width, phone 62%), framed as below
    const b = BODY[h.style] ?? BODY.core, c = st.canvas, asp = c.clientWidth && c.clientHeight ? c.clientWidth / c.clientHeight : VW / VH, phone = asp < 1;
    const th = Math.tan(FOV / 2), rx = -Math.sin(yaw), ry = Math.cos(yaw), rr = b.round ? b.hx * 1.15 : Math.abs(rx) * b.hx + Math.abs(ry) * b.hy; // half its width on screen
    // the body is as tall on screen as its rows need (about 36 px a floor, 35% to 80% of the height), and the house with
    // its roof stays in the frame. Desktop: the whole house fits the right half. Phone (narrow): a house of up to 8 floors
    // shows whole across 90% of the width, its right part beside the rows; a tower fills the height, centred right of
    // the rows, its sides may run off
    const hpx = c.clientHeight || VH, n = (H.find((x) => x.x === h.x && x.y === h.y)?.t.floors.length ?? 1), tall = phone && n > 8;
    const fill = Math.max(0.35, Math.min(phone ? 0.6 : 0.8, n * 36 / hpx)), top = mesh["house:" + h.style]?.hi[2] ?? b.z1;
    const dist = Math.max(3.2, (b.z1 - b.z0) / (2 * th * fill), (top + 0.2) / (2 * th * 0.95), tall ? 0 : 2 * rr / (2 * th * asp * (phone ? 0.9 : 0.42)));
    // the house's left edge as the camera will see it (its near corner looks bigger): project its corners, move the
    // target sideways until that edge sits where it should (NDC: desktop -0.08, phone 0.3); 4 passes settle it
    const want = -0.08, span = 0.45, cam: Cam = { tx: h.x, ty: h.y, tz: (b.z0 + b.z1) / 2, yaw, pitch: phone && !tall ? 0.34 : 0.16, dist }; // a little from above: trees and lamps in front drop below the house
    // one ring of points per block (core: the main block and the setback above it)
    const ring = (ins: number, z: number): V3[] => b.round ? Array.from({ length: 16 }, (_, i) => [h.x + b.hx * Math.cos(i * Math.PI / 8), h.y + b.hx * Math.sin(i * Math.PI / 8), z] as V3)
      : [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => [h.x + sx * (b.hx - ins), h.y + sy * (b.hy - ins), z] as V3);
    const blocks = b.set ? [ring(0, (b.z0 + b.set[0]) / 2), ring(b.set[1], (b.set[0] + b.z1) / 2)] : [ring(0, cam.tz)];
    let k = want + rr / (cam.dist * th * asp);
    if (phone) { const kk = tall ? 0.62 : 0.1, hw2 = cam.dist * th * asp; cam.tx = h.x - rx * kk * hw2; cam.ty = h.y - ry * kk * hw2; return cam; } // centre at 81% or 55% of the width
    for (let it = 0; it < 12; it++) {
      const hw2 = cam.dist * th * asp; cam.tx = h.x - rx * k * hw2; cam.ty = h.y - ry * k * hw2;
      const o = offOf(cam), M = mul(persp(FOV, asp, 0.3, 400), look([cam.tx + o[0], cam.ty + o[1], cam.tz + o[2]], [cam.tx, cam.ty, cam.tz]));
      const lefts = blocks.map((ps) => Math.min(...ps.map((q) => { const c4 = xf(M, [...q, 1]); return c4[0] / c4[3]; })));
      const lo = Math.min(...lefts), hiL = Math.max(...lefts);
      // every block's left edge on screen, between the rows and the right side: if they spread too far, step back
      if (hiL - lo > span) cam.dist *= 1.08;
      k += (want - lo) * 0.9;
    }
    { const hw2 = cam.dist * th * asp; cam.tx = h.x - rx * k * hw2; cam.ty = h.y - ry * k * hw2; }
    return cam;
  };
  /** floor n of N (1 = ground) on the house's face toward the camera: the point a leader ends on (the face's end nearest the
   * rows, the screen left) and the band of that storey on the face, in view units (1280 x 720) */
  const floorAnchors = (tid: string, N: number, minX = 0) => {
    const h = H.find((x) => x.t.id === tid); if (!h || !N) return null;
    const b = BODY[h.style] ?? BODY.core, e = eyeOf(), dx = e[0] - h.x, dy = e[1] - h.y, l = Math.hypot(dx, dy) || 1, ux = dx / l, uy = dy / l;
    const out: { p: number[]; band: number[][] }[] = [];
    for (let i = 0; i < N; i++) {
      const z0 = b.z0 + (b.z1 - b.z0) * i / N, z1 = b.z0 + (b.z1 - b.z0) * (i + 1) / N, zm = (z0 + z1) / 2, ins = b.set && zm > b.set[0] ? b.set[1] : 0;
      const hx = b.hx - ins, hy = b.hy - ins;
      // the face: a round wall's chord square to the view, or a box side the camera sees (it sees one or two); the one
      // that looks most at the camera, unless that one ends under the rows (a phone): then the other seen side
      type Face = { cx: number; cy: number; tx: number; ty: number; w: number };
      let faces: Face[];
      if (b.round) faces = [{ cx: h.x + ux * hx * 0.92, cy: h.y + uy * hx * 0.92, tx: -uy, ty: ux, w: hx * 0.8 }];
      else faces = ([[1, 0, Math.abs(ux)], [0, 1, Math.abs(uy)]] as number[][]).filter((q) => q[2] > 0.08).sort((p2, q) => q[2] - p2[2])
        .map(([ax]) => ax ? { cx: h.x + Math.sign(ux) * hx, cy: h.y, tx: 0, ty: 1, w: hy } : { cx: h.x, cy: h.y + Math.sign(uy) * hy, tx: 1, ty: 0, w: hx });
      let pick: { f: Face; L: number[]; Rt: number[] } | null = null;
      for (const f of faces) {
        const A = proj([f.cx - f.tx * f.w, f.cy - f.ty * f.w, zm]), B = proj([f.cx + f.tx * f.w, f.cy + f.ty * f.w, zm]); if (!A || !B) continue;
        const [L, Rt] = A[0] <= B[0] ? [A, B] : [B, A], c = { f, L, Rt };
        if (!pick || (pick.Rt[0] < minX + 20 && Rt[0] > pick.Rt[0])) pick = c;
      }
      if (!pick) return null;
      const { f: F, L, Rt } = pick, q = (u: number, z: number) => proj([F.cx + F.tx * F.w * u, F.cy + F.ty * F.w * u, z]) ?? [0, 0];
      // 14% in from the face's left end, or (a face that starts under the rows) the first point right of the rows
      const u = Math.min(0.9, Math.max(0.14, Rt[0] > L[0] ? (minX - L[0]) / (Rt[0] - L[0]) : 0.14)), p = [L[0] + (Rt[0] - L[0]) * u, L[1] + (Rt[1] - L[1]) * u];
      // the band's corners follow the face's own direction: u = -1 at one end, 1 at the other
      out.push({ p, band: [q(-1, z0 + 0.004), q(1, z0 + 0.004), q(1, z1 - 0.004), q(-1, z1 - 0.004)] });
    }
    return out;
  };
  /** the camera over a house's top floor: aimed at its floor, as far as its size needs */
  const cutCam = (h: { t: TownTower; x: number; y: number; style: string }, yaw: number): Cam => {
    const b = BODY[h.style] ?? BODY.core, tp = cut?.man.top?.[cut.man.top[h.style] ? h.style : "core"], rm = cut?.man.room?.[h.style], O = openOf(h);
    const zf = O.top ? (tp ? tp[0] : b.z1 * 0.9) : O.zf, office = 1.13 * (O.top ? (rm?.[0] ?? 1) : O.k);
    // as near as the office needs: a small office gets a close camera so it shows full size (the owner, 2026-12-18: "if
    // the office is small then zoom bigger to display the office with full size")
    return { tx: h.x + (O.top ? (rm?.[1] ?? 0) : 0), ty: h.y + (O.top ? (rm?.[2] ?? 0) : 0), tz: zf + 0.05, yaw, pitch: 0.8, dist: (0.8 + 4.4 * office) * wide() };
  };
  const go = (to: { tx: number; ty: number; tz: number; pitch: number; dist: number }) => { Object.assign(view, to); clampView(); syncGoal(); };
  return {
    /** go to a level: the town, the street before a house (its front is on the page), or the house's floor cut open */
    focus: (kind: "town" | "street" | "cut", tid = "", n?: number, N?: number) => {
      const h = H.find((x) => x.t.id === tid);
      if (focus.kind === "town" && kind !== "town") townCam = camNow();
      focus = { kind, id: tid, n, N }; lampKey = "";
      if (kind === "town" || !h) { const back = focus.kind === "street"; focus = { kind: "town", id: "" }; flyTo(townCam ?? { ...HOME, yaw: view.yaw, dist: HOME.dist * wide() }, 900, back); return; }
      // straight in at the heading you look from now: no turn to another side first
      if (kind === "street") flyTo(streetCam(h, fly ? fly.to.yaw : view.yaw), 900, true);
      else { // down onto the picked floor (the top floor: under the roof; its height and size come with the cut)
        const yaw = fly ? fly.to.yaw : view.yaw; flyTo(cutCam(h, yaw)); pickRoom(h.style);
        if (!cut) void loadCut().then(() => { if (fly && focus.kind === "cut" && focus.id === tid) fly.to = { ...cutCam(h, fly.to.yaw) }; }); }
    },
    /** the floors' points and bands on a house (the street view's leaders) */
    anchors: floorAnchors,
    /** the street view framed again for a new box size (a resize, Split or fullscreen) */
    reframe: () => { if (focus.kind !== "street" || fly) return; const h = H.find((x) => x.t.id === focus.id); if (h) { Object.assign(view, streetCam(h, view.yaw)); syncGoal(); } },
    /** called once each time the camera lands (its level and house) */
    land: (cb: ((kind: string, id: string) => void) | null) => { landCb = cb; },
    /** the floor's roles (one robot each) and their tags */
    roles: (r: RoleNow[], els: Record<string, HTMLElement | null>) => {
      // check builds only (VITE_OFFICE_FAIL=Dev,QA): those roles get a failed run and no run going; empty in the shipped build
      const ff = (import.meta.env.VITE_OFFICE_FAIL ?? "").split(",").filter(Boolean); if (ff.length) r = r.map((x) => (ff.includes(x.role) ? { ...x, failed: 1, now: 0, wait: 0 } : x));
      roles = r; botTags = els; cut?.floor.set(r); },
    /** sessions with no plan (last 24 h): live ones walk, an ended one walks into the hall; their tags and the hall's */
    free: (list: FreeSess[], tags: Record<string, HTMLElement | null>, hall: HTMLElement | null) => { walk?.set(list); freeTags = tags; hallTag = hall; freeLive = list.filter((x) => x.live).length; },
    set: (next: TownTower[]) => { if (next.length === T.length && next.every((x, i) => x.id === T[i].id)) { T = next; H = place(); } },
    /** the camera on a point of the town (the Office checks: a walker or the hall up close) */
    lookAt: (x: number, y: number, dist: number, pitch = 0.6) => { goal.tx = x; goal.ty = y; goal.dist = dist; goal.pitch = pitch; },
    /** the walkers now (the Office checks): where each is, on its block or on its way into the hall */
    walkers: () => (walk?.walkers() ?? []).map((w) => ({ id: w.id, x: +w.x.toFixed(2), y: +w.y.toFixed(2), exit: !!w.exit })),
    /** lamps lit now, cells that had more than 8 lamps (0 expected), instances last frame: for the frame-cost check */
    stats: () => ({ lamps: lampN, lampDrop, inst: iN }),
    /** the town's layout now (the Office checks): houses drawn, those on grown streets, streets, how far the land moved out */
    layout: () => ({ houses: H.length, projects: T.length, grown: grownN, streets: L.segs.length, d: +D.toFixed(2), half: +HALF.toFixed(2), green: greenN, segs: L.segs.map((s) => [s.x0, s.y0, s.x1, s.y1]), at: H.map((h) => [h.t.id, +h.x.toFixed(3), +h.y.toFixed(3)]) }),
    /** the house under a point of the view (1280 x 720 units): the nearest box the ray enters */
    hit: (vx: number, vy: number) => {
      if (focus.kind !== "town") return null;
      const { o, d } = ray(vx, vy); let best: string | null = null, bt = 1e9;
      // the Free work hall answers as "__hall" (its own box, the lot's half size round it)
      const boxes: [string, number[], number[]][] = hall && mesh.hall ? [["__hall", [hall.x - hall.lot, hall.y - hall.lot, 0], [hall.x + hall.lot, hall.y + hall.lot, mesh.hall.hi[2] + 0.4]]] : [];
      for (const [bid, lo, hi] of boxes) { let t0 = 0, t1 = 1e9, ok = true;
        for (let a = 0; a < 3 && ok; a++) { if (Math.abs(d[a]) < 1e-6) { if (o[a] < lo[a] || o[a] > hi[a]) ok = false; continue; }
          let u = (lo[a] - o[a]) / d[a], w = (hi[a] - o[a]) / d[a]; if (u > w) [u, w] = [w, u]; t0 = Math.max(t0, u); t1 = Math.min(t1, w); if (t0 > t1) ok = false; }
        if (ok && t0 < bt) { bt = t0; best = bid; } }
      for (const h of H) { const m = mesh["house:" + h.style]; if (!m) continue;
        const lo = [m.lo[0] + h.x - 0.3, m.lo[1] + h.y - 0.3, 0], hi = [m.hi[0] + h.x + 0.3, m.hi[1] + h.y + 0.3, m.hi[2] + 0.4]; let t0 = 0, t1 = 1e9, ok = true;
        for (let a = 0; a < 3 && ok; a++) { if (Math.abs(d[a]) < 1e-6) { if (o[a] < lo[a] || o[a] > hi[a]) ok = false; continue; }
          let u = (lo[a] - o[a]) / d[a], w = (hi[a] - o[a]) / d[a]; if (u > w) [u, w] = [w, u]; t0 = Math.max(t0, u); t1 = Math.min(t1, w); if (t0 > t1) ok = false; }
        if (ok && t0 < bt) { bt = t0; best = h.t.id; } }
      return best; },
    /** the door you can see, in view units: the house's foot on the side that faces the camera */
    door: (tid: string) => { const h = H.find((x) => x.t.id === tid); if (!h) return null; const e = eyeOf(), dx = e[0] - h.x, dy = e[1] - h.y, l = Math.hypot(dx, dy) || 1;
      const p = proj([h.x + dx / l * 1.25, h.y + dy / l * 1.25, 0.3]), q = proj([h.x + dx / l * 1.25, h.y + dy / l * 1.25, 0.8]); if (!p || !q) return null;
      const hgt = Math.max(8, Math.abs(p[1] - q[1])); return { x: p[0] - hgt * 0.45, y: p[1] - hgt, w: hgt * 0.9, h: hgt }; },
    /** a quarter turn, d = 1 right or -1 left (Q / E and the chips); returns the side the view now faces */
    turn: (d: number) => { if (view.spin) return null; const from = view.yaw; view.to = from + d * Math.PI / 2; view.spin = { from, to: view.to, t0: performance.now() };
      return ["North", "East", "South", "West"][((Math.round((view.to + Math.PI / 4) / (Math.PI / 2)) % 4) + 4) % 4]; },
    time: (tod: Tod) => { view.tod = tod; },
    weather: (w: Wx) => { view.wx = w; },
    state: () => ({ tod: view.tod, wx: view.wx }),
    /** drag: move the target over the ground (view units) */
    pan: (dx: number, dy: number) => { if (focus.kind !== "town" || fly) return; const a = ground(VW / 2, VH / 2), b = ground(VW / 2 - dx, VH / 2 - dy); if (a && b) { goal.tx += b[0] - a[0]; goal.ty += b[1] - a[1]; clampGoal(); } },
    /** drag: turn and tilt round the target (the owner: "drag to change the angle view like the galaxy style") */
    orbit: (dx: number, dy: number) => { if (focus.kind === "street" || fly) return; if (view.spin) { view.yaw = view.spin.to; view.spin = null; syncGoal(); } goal.yaw -= dx * 0.006; goal.pitch += dy * 0.005; clampGoal(); },
    zoomAt: (f: number, vx: number, vy: number) => { if (fly) return; if (focus.kind === "cut") { goal.dist /= f; clampGoal(); return; } if (focus.kind !== "town") return; const g0 = ground(vx, vy); goal.dist /= f; if (g0) { const k = 1 - 1 / f; goal.tx += (g0[0] - goal.tx) * k; goal.ty += (g0[1] - goal.ty) * k; } clampGoal(); },
    fit: () => go({ ...WHOLE, dist: WHOLE.dist * wide() }),
    home: () => go({ ...HOME, dist: HOME.dist * wide() }),
    stop: () => { alive = false; cancelAnimationFrame(raf); },
  };
}
