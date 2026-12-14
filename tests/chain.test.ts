import { describe, expect, it } from "vitest";
import { askedBy, chainPages } from "../web/src/chain";
import type { PlanResult, PlanStep, Run } from "../web/src/data";

// plan page C, the step's Replies (the owner, 2026-12-14: "the result in the step need to store the chain of reply like the
// session has"; "move back and forth with default is the latest page"): every reply of a step, oldest first, each linked to
// its run through the step version's result, since a run on a step often has no step id (a review answer, an own turn)
const res = (id: string, runId: string): PlanResult =>
  ({ id, planId: "p", stepId: "s1", run: 1, runId, machine: "pc", sessionId: "se-" + runId, state: "done", reply: "", startedAt: "" }) as PlanResult;
const sv = {
  id: "p_s1", planId: "p", stepId: "s1", state: "done", updatedAt: "",
  versions: [
    { n: 1, state: "now", reply: "old, before the link", at: "2026-11-20T00:00:00Z", planVersion: 1 },
    { n: 2, state: "now", reply: "started", at: "2026-12-08T07:16:00Z", planVersion: 2, resultId: "p_s1_a" },
    { n: 3, state: "done", reply: "built", at: "2026-12-08T07:40:00Z", planVersion: 2, resultId: "p_s1_a" },
    { n: 4, state: "done", reply: "own turn report", at: "2026-12-10T05:13:00Z", planVersion: 3, resultId: "p_s1_b" },
  ],
} as unknown as PlanStep;
const run = (id: string, f: Partial<Run>): Run => ({ id, planId: "p", action: "message", status: "done", createdAt: "", ...f }) as Run;

describe("step reply chain", () => {
  const runs = [
    run("a", { stepId: "s1", createdAt: "2026-12-08T07:11:00Z" }),
    run("b", { createdAt: "2026-12-10T04:11:00Z", prompt: "(the session's own turn) Background command" }), // no step id
    run("q", { stepId: "s1", kind: "qa", createdAt: "2026-12-09T01:00:00Z" }), // Ask on the step: no step version
    run("x", { stepId: "s2", createdAt: "2026-12-09T02:00:00Z" }), // another step
  ];
  const pages = chainPages("s1", sv, [res("p_s1_a", "a"), res("p_s1_b", "b")], runs, "p");
  it("lists every reply oldest first, with the Ask run in its place", () => {
    expect(pages.map((p) => p.ver?.reply ?? `run ${p.runId}`)).toEqual(["old, before the link", "started", "built", "run q", "own turn report"]);
  });
  it("links a page to its run through the result, also for a run with no step id", () => {
    expect(pages.map((p) => p.runId)).toEqual(["", "a", "a", "q", "b"]);
  });
  it("puts the run card on the last page of each run only", () => {
    expect(pages.map((p) => p.lastOfRun)).toEqual([false, false, true, true, true]);
  });
  it("reads who asked from the prompt", () => {
    expect(askedBy("(the session's own turn) Background")).toBe("the session's own turn");
    expect(askedBy('The owner answered your result "x"')).toBe("you, on the review card");
    expect(askedBy("Work on step s1")).toBe("you");
  });
});
