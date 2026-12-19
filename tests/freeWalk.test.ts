// Free sessions in the town (office3d/freeWalk.ts): walkers stay on the sidewalks, an ended one walks into the hall.
import { describe, expect, it } from "vitest";
import { at, avenuesOf, blockLoop, exitPath, makeWalk, WALK, type Hall } from "../web/src/office3d/freeWalk";
import city from "../web/public/town3d/city.json";

const man = city as unknown as { houses: { x: number; y: number }[]; rings: { inner: number; outer: number }; hall?: Hall };
const hall: Hall = man.hall ?? { x: 17.3, y: 2.5, door: [17.3, 1.55], gate: [17.3, 0.48], lot: 1.5 };
const aves = avenuesOf(man.houses);
// the sidewalks of city_v3.py: inner 4.80 to 4.95, outer 15.40 to 15.55, avenue walks 0.40 to 0.56 off the middle
const onWalk = (x: number, y: number) => {
  const r = Math.hypot(x, y);
  if (r >= 4.8 - 0.01 && r <= 4.95 + 0.01) return true;
  if (r >= 15.4 - 0.01 && r <= 15.55 + 0.01) return true;
  if (r > 4.7 && r < 15.4) return aves.some((a) => { const off = Math.abs(-Math.sin(a) * x + Math.cos(a) * y), along = Math.cos(a) * x + Math.sin(a) * y; return along > 0 && off >= 0.4 - 0.01 && off <= 0.56 + 0.01; });
  return false;
};

describe("free walkers", () => {
  it("every block loop runs on the sidewalks only", () => {
    let off = 0, n = 0;
    for (let i = 0; i < aves.length; i++) for (let span = 1; span <= 3; span++) {
      const q = blockLoop(aves, i, span), L = q.cum[q.cum.length - 1];
      for (let s = 0; s < L; s += 0.05) { const a = at(q, s); n++; if (!onWalk(a.x, a.y)) off++; }
    }
    expect(n).toBeGreaterThan(1000);
    expect(off).toBe(0);
  });
  it("the way to the hall ends at its door and keeps to the walks until the east road", () => {
    for (let i = 0; i < aves.length; i++) {
      const q = blockLoop(aves, i, 2), L = q.cum[q.cum.length - 1];
      for (const rev of [false, true]) {
        const e = exitPath(q, L * 0.3, rev, hall), EL = e.cum[e.cum.length - 1], end = at(e, EL);
        expect(Math.hypot(end.x - hall.door[0], end.y - hall.door[1])).toBeLessThan(1e-6);
        for (let s = 0; s < EL; s += 0.05) { const a = at(e, s); if (a.x > WALK.outer - 0.2 && Math.abs(a.y - hall.gate[1]) < 0.02) continue; if (a.x >= hall.gate[0] - 1e-6) continue; expect(onWalk(a.x, a.y)).toBe(true); }
      }
    }
  });
  it("a live session walks; when it ends it walks in and is gone; ended at the first read are inside already", () => {
    const w = makeWalk(aves, hall);
    w.set([{ id: "a1", t: "x", live: true, lastAt: "" }, { id: "b2", t: "y", live: false, lastAt: "" }]);
    expect(w.walkers().map((x) => x.id)).toEqual(["a1"]);
    w.tick(1);
    w.set([{ id: "a1", t: "x", live: false, lastAt: "" }]);
    expect(w.walkers()[0].exit).not.toBeNull();
    for (let k = 0; k < 4000 && w.walkers().length; k++) w.tick(0.1);
    expect(w.walkers().length).toBe(0);
  });
});

import { freeOf } from "../web/src/office3d/model";
describe("free sessions (no plan, last 24 h)", () => {
  const now = Date.parse("2026-12-19T12:00:00Z") / 1000, iso = (h: number) => new Date((now - h * 3600) * 1000).toISOString();
  const S = (id: string, h: number) => ({ id, title: "Continue: " + id, firstPrompt: "", lastAt: iso(h) }) as never;
  it("drops plan sessions and old ones; live = a beat under 3 minutes", () => {
    const out = freeOf([S("a", 1), S("lead", 1), S("ran", 2), S("old", 30), S("b", 0.1)], [{ id: "p", sessionId: "lead" } as never], [{ planId: "p", sessionId: "ran" } as never],
      [{ id: "b", beatAt: iso(1 / 60) }, { id: "a", beatAt: iso(0.5) }], now);
    expect(out.map((x) => [x.id, x.live])).toEqual([["b", true], ["a", false]]);
  });
});

describe("every session id gets a valid walker", () => {
  it("looks 0 to 4 and a loop on the walks for 2000 ids (hash shifts stay unsigned)", () => {
    const w = makeWalk(aves, hall);
    const ids = Array.from({ length: 2000 }, (_, i) => `${(i * 2654435761 >>> 0).toString(16)}-${i}-49ab-9494-4e111e482657`);
    w.set(ids.map((id) => ({ id, t: "", live: true, lastAt: "" })));
    const ws = w.tick(0.1);
    expect(ws.length).toBe(2000);
    expect(ws.every((x) => x.look >= 0 && x.look <= 4 && Number.isFinite(x.x) && Number.isFinite(x.y))).toBe(true);
  });
});
