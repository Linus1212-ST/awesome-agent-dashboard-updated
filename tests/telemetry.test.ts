import { describe, expect, it } from "vitest";
import { find, groupBy, inDays, median, pct, rpRows, sinceIso, telRows, totals, type TelRun } from "../web/src/telemetry";

const NOW = new Date(2026, 11, 23, 12, 0, 0);
const at = (daysAgo: number, h = 10) => new Date(2026, 11, 23 - daysAgo, h, 0, 0).toISOString();
const run = (id: string, daysAgo: number, more: Partial<TelRun> = {}): TelRun => ({
  id, action: "message", status: "done", startedAt: at(daysAgo, 9), endedAt: at(daysAgo), model: "claude-fable-5-2", costUsd: 1, prompt: `task ${id}`,
  tel: { inputTokens: 10, outputTokens: 100, cacheReadTokens: 1000, cacheWriteTokens: 5, modelCalls: 2, toolCalls: 3, firstReplyMs: 4000 }, ...more,
});
const RUNS: TelRun[] = [
  run("a", 0), run("b", 0, { status: "failed", tel: undefined }), run("c", 3, { tel: { outputTokens: 50, firstReplyMs: 8000, firstChunkMs: 900 } }),
  run("d", 10, { planId: "p1" }), run("old", 20), run("going", 0, { status: "running", endedAt: undefined }), run("stop", 0, { action: "stop" }),
  run("q", 0, { ownerText: "> > quoted   answer", prompt: "wrapped" }),
];
const rows = telRows(RUNS, (r) => (r.planId ? "core" : "no plan"));

describe("telemetry", () => {
  it("keeps ended start and message runs, newest first, with the owner's words as the task", () => {
    expect(rows.map((r) => r.id).sort()).toEqual(["a", "b", "c", "d", "old", "q"]);
    expect(rows[rows.length - 1].id).toBe("old");
    expect(rows.find((r) => r.id === "q")!.title).toBe("quoted answer");
    expect(rows.find((r) => r.id === "a")).toMatchObject({ out: 100, inNew: 15, cached: 1000, tools: 3, calls: 2, reply: 4000, chunk: null, model: "fable-5-2", project: "no plan", has: true });
    expect(rows.find((r) => r.id === "b")).toMatchObject({ has: false, out: 0, reply: null });
  });
  it("cuts by days with today and sums a range", () => {
    expect(inDays(rows, 1, NOW).map((r) => r.id).sort()).toEqual(["a", "b", "q"]);
    expect(inDays(rows, 7, NOW)).toHaveLength(4);
    expect(inDays(rows, 14, NOW)).toHaveLength(5);
    expect(new Date(sinceIso(14, NOW)).getDate()).toBe(10);
    const t = totals(inDays(rows, 7, NOW));
    expect(t).toMatchObject({ runs: 4, bad: 1, noTel: 1, out: 250, tools: 6, cost: 4, reply: 4000, replyMax: 8000, replyN: 3, chunk: 900, chunkN: 1 });
  });
  it("median, slow 1 in 10, groups and the search", () => {
    expect(median([])).toBeNull();
    expect(median([3, 1, 2])).toBe(2);
    expect(median([1, 2, 3, 4])).toBe(2.5);
    expect(pct([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.9)).toBe(10);
    expect(groupBy(rows, "day").map((g) => g.key)).toEqual(["2026-12-03", "2026-12-13", "2026-12-20", "2026-12-23"]);
    expect(groupBy(rows, "project").map((g) => [g.key, g.runs])).toEqual([["no plan", 5], ["core", 1]]);
    expect(find(rows, { q: "TASK c" }).map((r) => r.id)).toEqual(["c"]);
    expect(find(rows, { status: "failed" }).map((r) => r.id)).toEqual(["b"]);
    expect(find(rows, { project: "core", model: "fable-5-2" }).map((r) => r.id)).toEqual(["d"]);
  });
  it("/rp gives three rows that say when there is no first chunk yet", () => {
    const r = rpRows(rows, NOW);
    expect(r.map((x) => x.id)).toEqual(["rp-1", "rp-7", "rp-14"]);
    expect(r[0].label).toBe("Today: 3 runs · 200 tokens out");
    expect(r[0].value).toBe("$3.00");
    expect(r[0].sub).toContain("first chunk no data yet");
    expect(r[1].sub).toContain("first chunk 0.9 s");
    expect(r[1].sub).toContain("1 failed or lost");
  });
});

import { OLD_BRIDGE, mergeReport } from "../web/src/reportData";

describe("the Report tab's rows from the bridges", () => {
  it("merges every box once, keeps the bridge's title, and names an old bridge", () => {
    const a = { id: "a", action: "message", status: "done", startedAt: at(0, 9), endedAt: at(0), title: "> from the bridge", titleMore: true };
    const got = mergeReport([{ box: "pc", got: { runs: [a] } }, { box: "linux", got: { runs: [a, { ...a, id: "b" }] } }, { box: "off", error: "its bridge does not answer" }]);
    expect(got.error).toBe("");
    expect(got.runs!.map((r) => r.id)).toEqual(["a", "b"]);
    const row = telRows(got.runs!, () => "")[0];
    expect(row.title).toBe("from the bridge");
    expect(row.more).toBe(true);
    expect(mergeReport([{ box: "pc", error: "ask for claude or firestore" }])).toEqual({ runs: null, error: OLD_BRIDGE });
    expect(mergeReport([{ box: "pc", error: "its bridge does not answer" }]).error).toBe("its bridge does not answer");
  });
});
