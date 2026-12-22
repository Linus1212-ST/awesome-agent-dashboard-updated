// The Office town draws every project, for any number of projects (the owner, 2026-12-21: "the office map need to have
// flexible display for building so more or less number of building still can draw on the town"; 2026-12-22: "E. Grown
// streets (recommended)", "A. Fixed (recommended)"). These checks read the shipped town data (web/public/town3d/city.json)
// and the page's own layout functions: every town size keeps the walls (a place for every house, no two lots overlap, no
// lot on a street or the ring road), a bigger town never moves a house of a smaller one, and up to 9 projects nothing grows.
import { describe, expect, it } from "vitest";
import fs from "node:fs";
import { grownTown, greenOf, layoutFaults, chainsOf, type Grow } from "../web/src/office3d/grow";
import { streetLoop, at, WALK } from "../web/src/office3d/freeWalk";

const man = JSON.parse(fs.readFileSync("web/public/town3d/city.json", "utf8")) as { grow: Grow; rings: { outer: number; half: number }; zones: Record<string, number[]>; light_zone: string[]; lights: unknown[]; meshes: { name: string }[] };
const G = man.grow, R = man.rings;

describe("the grown town", () => {
  it("has the data the page needs", () => {
    expect(G.slots.length).toBe(191); // projects 10 to 200
    expect(man.light_zone.length).toBe(man.lights.length);
    const names = man.meshes.map((m) => m.name);
    for (const n of ["static", "scatter", ...Object.keys(man.zones), "u:grass", "u:road", "u:walk", "u:line", "u:lot", "u:bank", "u:water", "tree:0:0", "tree:1:0", "tree:2:2", "pond", "bed", "lamp"]) expect(names, n).toContain(n);
  });
  it("grows nothing up to 9 projects: today's town", () => {
    const L = grownTown(G, 0, R.outer, R.half);
    expect(L.d).toBe(0); expect(L.half).toBe(R.half); expect(L.segs.length).toBe(0); expect(L.lots.length).toBe(0);
  });
  it("gives every house a place, with no lot on another lot, a street or the ring road, at every town size", () => {
    for (let n = 1; n <= G.slots.length; n++) {
      const L = grownTown(G, n, R.outer, R.half), f = layoutFaults(L, G.lot);
      expect(L.lots.length, `places at ${n}`).toBe(n);
      expect(f, `faults at ${n}`).toEqual({ overlap: 0, onRoad: 0 });
      const near = Math.min(...L.lots.map((p) => Math.hypot(p.x, p.y))) - G.lot * Math.SQRT2;
      expect(near, `clear of the ring road at ${n}`).toBeGreaterThan(R.outer + 0.95);
    }
  });
  it("never moves an older house or street when a project is added", () => {
    let was = grownTown(G, 1, R.outer, R.half);
    for (let n = 2; n <= G.slots.length; n++) {
      const L = grownTown(G, n, R.outer, R.half);
      expect(L.lots.slice(0, n - 1)).toEqual(was.lots); expect(L.segs.slice(0, was.segs.length)).toEqual(was.segs);
      expect(L.d).toBeGreaterThanOrEqual(was.d); was = L;
    }
  });
  it("is the same town on every open", () => {
    expect(grownTown(G, 21, R.outer, R.half)).toEqual(grownTown(G, 21, R.outer, R.half));
    const a = grownTown(G, 21, R.outer, R.half); expect(greenOf(a, R.outer, [])).toEqual(greenOf(a, R.outer, []));
  });
  it("fills the land between the streets, clear of every lot and street", () => {
    for (const n of [7, 21, 60]) {
      const L = grownTown(G, n, R.outer, R.half), g = greenOf(L, R.outer, [], G.lot);
      expect(g.length, `green at ${n}`).toBeGreaterThan(40);
      for (const t of g) {
        expect(L.lots.some((p) => Math.abs(t.x - p.x) < G.lot + 0.5 && Math.abs(t.y - p.y) < G.lot + 0.5), "on a lot").toBe(false);
        expect(Math.hypot(t.x, t.y)).toBeGreaterThan(R.outer + 2); expect(Math.abs(t.x) > 1 && Math.abs(t.y) > 1, "on a road out").toBe(true);
      }
    }
  });
  it("gives the walkers a loop on every grown street, on its walks, clear of every lot (the owner: \"walk all streets\")", () => {
    for (const n of [7, 21, 60, 191]) {
      const L = grownTown(G, n, R.outer, R.half), chains = chainsOf(L.segs);
      const ends = L.segs.filter((s) => !L.segs.some((q) => Math.abs(q.x0 - s.x1) < 1e-6 && Math.abs(q.y0 - s.y1) < 1e-6)).length;
      expect(chains.length, `one loop per street end at ${n}`).toBe(ends);
      const covered = new Set<number>();
      for (const c of chains) {
        const loop = streetLoop(c), len = loop.cum[loop.cum.length - 1]; expect(len).toBeGreaterThan(12);
        for (let s = 0; s < len; s += 0.2) {
          const p = at(loop, s), r = Math.hypot(p.x, p.y);
          const d = L.segs.map((q) => { const vx = q.x1 - q.x0, vy = q.y1 - q.y0, t = Math.max(0, Math.min(1, ((p.x - q.x0) * vx + (p.y - q.y0) * vy) / (vx * vx + vy * vy))); return Math.hypot(p.x - q.x0 - t * vx, p.y - q.y0 - t * vy); });
          const near = Math.min(...d); covered.add(d.indexOf(near));
          expect(near < 0.62 || Math.abs(r - WALK.outer) < 0.35, `on a walk at ${n}: ${near.toFixed(2)} from a street, radius ${r.toFixed(2)}`).toBe(true);
          expect(L.lots.some((q) => Math.abs(p.x - q.x) < G.lot && Math.abs(p.y - q.y) < G.lot), "inside a lot").toBe(false);
        }
      }
      expect(covered.size, `every street walked at ${n}`).toBe(L.segs.length);
    }
  });
});
