import { describe, expect, it } from "vitest";
import { type Field, type Picks, costOf, countsOf, hintsOf, hitsOf, passes, pickedCount, takeTyped, toggle, typed, valuesOf, when, wordsOf } from "../web/src/filter";

// The list filter's rules (the owner, 2026-12-28: "create the dynamic multi select filter so I can filter and see what
// I want to see"): or inside a field, and across fields, not leaves a value out, a count follows the other picks.
type Row = { t: string; project: string; models: string[]; status: string };
const NAMES: Record<string, string> = { dash: "Dashboard", game: "Phế Thổ Tactics", "": "no project" };
const F: Field<Row>[] = [
  { key: "project", label: "Project", of: (r) => [r.project], name: (v) => NAMES[v] ?? v },
  { key: "model", label: "Model", of: (r) => r.models },
  { key: "status", label: "Status", of: (r) => [r.status], order: ["running", "done"] },
];
const ROWS: Row[] = [
  { t: "office floor", project: "dash", models: ["fable", "opus"], status: "done" },
  { t: "office town", project: "dash", models: ["haiku"], status: "running" },
  { t: "sword swing", project: "game", models: ["opus"], status: "done" },
  { t: "free chat", project: "", models: ["haiku", "opus"], status: "failed" },
];
const values = (picks: Picks) => (key: string) => [...countsOf(ROWS, F, picks, key).keys()];
const ids = (rows: Row[]) => rows.map((r) => r.t);

describe("the list filter", () => {
  it("joins values of one field with or, fields with and, and leaves out a value marked not", () => {
    let p = toggle(toggle({}, "project", "dash", "inc"), "project", "game", "inc");
    expect(ids(hitsOf(ROWS, F, p))).toEqual(["office floor", "office town", "sword swing"]);
    p = toggle(p, "model", "haiku", "exc");
    expect(ids(hitsOf(ROWS, F, p))).toEqual(["office floor", "sword swing"]);
    p = toggle(p, "status", "done", "inc");
    expect(pickedCount(p)).toBe(4);
    expect(ROWS.filter((r) => passes(r, F, p)).length).toBe(2);
    expect(ids(hitsOf(ROWS, F, p, ["floor"], (r) => r.t))).toEqual(["office floor"]);
  });
  it("takes a pick off on the second press and never keeps a value both ticked and left out", () => {
    let p = toggle({}, "model", "opus", "inc");
    p = toggle(p, "model", "opus", "exc");
    expect(p.model).toEqual({ inc: [], exc: ["opus"] });
    expect(toggle(p, "model", "opus", "exc")).toEqual({});
  });
  it("counts each value over the rows the other fields let pass, and keeps a pick that no row holds", () => {
    const p = toggle(toggle({}, "project", "dash", "inc"), "model", "gone", "inc");
    expect(Object.fromEntries(countsOf(ROWS, F, p, "project"))).toEqual({ dash: 0, game: 0, "": 0 }); // model gone: no row
    const q = toggle({}, "project", "dash", "inc");
    expect(Object.fromEntries(countsOf(ROWS, F, q, "model"))).toEqual({ fable: 1, opus: 1, haiku: 1 });
    expect(Object.fromEntries(countsOf(ROWS, F, q, "project"))).toEqual({ dash: 2, game: 1, "": 1 }); // its own picks do not cut it
    expect(countsOf(ROWS, F, p, "model").get("gone")).toBe(0);
    expect(valuesOf(F[2], countsOf(ROWS, F, {}, "status"))).toEqual(["running", "done", "failed"]); // the fixed order first
    expect(valuesOf(F[0], countsOf(ROWS, F, q, "project"), q.project)[0]).toBe("dash"); // picked first
  });
  it("reads field words typed in the search box by the shown name, accents or not", () => {
    const t = typed("office project:dashboard,phetho -status:done", F, values({}));
    expect(t).toEqual({ adds: [{ key: "project", v: "dash", kind: "inc" }, { key: "project", v: "game", kind: "inc" }, { key: "status", v: "done", kind: "exc" }], rest: "office", done: true });
    expect(typed("project:nothing", F, values({})).done).toBe(false);
    expect(typed("mod:opus", F, values({})).adds).toEqual([{ key: "model", v: "opus", kind: "inc" }]); // the start of a field word
    expect(wordsOf("Office project:dash http://x", F)).toEqual(["office", "http://x"]); // a colon word that names no field stays a word
    expect(takeTyped("office project:dash", {}, F, values({}))).toBeNull(); // not finished: no space yet
    expect(takeTyped("office project:dash ", {}, F, values({}))).toEqual({ q: "office ", picks: { project: { inc: ["dash"], exc: [] } } });
    expect(takeTyped("project:dash", {}, F, values({}), true)?.q).toBe(""); // Enter takes it
    expect(takeTyped("project:zzz ", {}, F, values({}))).toBeNull();
  });
  it("offers fields, then the values of the field, and nothing for a short plain word", () => {
    const counts = (key: string) => countsOf(ROWS, F, {}, key);
    expect(hintsOf("o", F, counts)).toEqual([]);
    expect(hintsOf("office pr", F, counts)).toEqual([{ kind: "field", field: "project", label: "Project", not: false }]);
    expect(hintsOf("-status:", F, counts).map((h) => (h.kind === "value" ? h.v + h.n + h.not : ""))).toEqual(["running1true", "done2true", "failed1true"]);
    expect(hintsOf("zzz:", F, counts)[0]).toEqual({ kind: "unknown", word: "zzz" });
  });
  it("buckets dates and costs", () => {
    const now = Date.parse("2026-12-28T12:00:00Z");
    expect([when("2026-12-28T01:00:00Z", now), when("2026-12-24T01:00:00Z", now), when("2026-12-05T01:00:00Z", now), when("2026-10-05T01:00:00Z", now), when("", now)])
      .toEqual(["today", "last 7 days", "last 30 days", "older than 30 days", "no date"]);
    expect([costOf(0), costOf(0.5), costOf(5), costOf(20), costOf(80), costOf(undefined)]).toEqual(["$0", "under $1", "$1 to $10", "$10 to $50", "over $50", "$0"]);
  });
});
