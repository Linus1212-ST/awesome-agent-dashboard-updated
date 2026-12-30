// The Office on real records (plan 0fc31c73 s3, s7, s9): towers = projects, floors = plans, roles, attempt or step, XP.
import { describe, expect, it } from "vitest";
import { floorRoles, roleOf, runKind, streak, tapsOf, towersOf, xpOfPlans } from "../web/src/office3d/model";
import { XP_BUILD, XP_CHECK, XP_FIRST, buildPlan, xpAt } from "../web/src/office";
import type { InboxItem, Plan, PlanStep, Project, Run } from "../web/src/data";

const now = Date.parse("2026-12-16T12:00:00Z") / 1000;
const iso = (h: number) => new Date((now - h * 3600) * 1000).toISOString();
const plan = (id: string, project?: string, at = 1): Plan => ({ id, title: id, sessionId: "lead-" + id, machine: "K", cwd: "K:/x", workType: "", status: "open", current: 1, createdAt: iso(at), updatedAt: iso(at), ...(project ? { project } : {}) });
const run = (id: string, planId: string, x: Partial<Run> = {}): Run => ({ id, machine: "K", status: "done", action: "message", createdAt: iso(1), startedAt: iso(1), endedAt: iso(0.5), planId, sessionId: "s-" + id, ...x } as Run);

describe("roles", () => {
  const p = plan("p1");
  it("a tap wins, then the role the lead gave, then the job: check = QA, the plan's own session = Leader, else Dev", () => {
    expect(roleOf(run("a", "p1", { sessionId: "lead-p1" }), p, {})).toBe("Leader");
    expect(roleOf(run("b", "p1", { action: "step_check" }), p, {})).toBe("QA");
    expect(roleOf(run("c", "p1"), p, {})).toBe("Dev");
    expect(roleOf(run("d", "p1", { role: "DBA" }), p, {})).toBe("DBA");
    expect(roleOf(run("e", "p1", { role: "DBA" }), p, tapsOf([{ id: "s-e", role: "QA", at: "" }]))).toBe("QA");
  });
  it("a later run of a part's session keeps the role its lead gave", () => {
    const rows = floorRoles(p, [run("start", "p1", { role: "DBA", sessionId: "part" }), run("msg", "p1", { sessionId: "part" })], 0, {}, now);
    expect(rows.find((r) => r.role === "DBA")!.runs.map((r) => r.id).sort()).toEqual(["msg", "start"]);
  });
  it("each run is an attempt or a step", () => {
    expect(runKind(run("a", "p1", { stepId: "s3" }))).toBe("step");
    expect(runKind(run("b", "p1", { answerStep: "s2" }))).toBe("step");
    expect(runKind(run("c", "p1"))).toBe("attempt");
  });
  it("the floor counts runs at work, fresh fails and what waits for PO; a run marked running for days is not at work", () => {
    const rows = floorRoles(p, [run("a", "p1", { status: "running", endedAt: undefined }), run("b", "p1", { status: "failed", action: "check" }),
      run("c", "p1", { status: "running", startedAt: iso(30), endedAt: undefined }), run("x", "other")], 2, {}, now);
    const by = Object.fromEntries(rows.map((r) => [r.role, r]));
    expect(rows.map((r) => r.role)).toEqual(["PO", "Leader", "Dev", "DBA", "QA"]);
    expect(by.Dev.runs.length).toBe(2);
    expect(by.Dev.now).toBe(1);
    expect(by.QA.failed).toBe(1);
    expect(by.PO.wait).toBe(2);
  });
});

describe("town", () => {
  const projects: Project[] = [{ id: "kai", name: "kai" }, { id: "b", name: "Shop" }];
  it("one tower per project, one floor per plan (newest on top); a plan with no project goes to the default", () => {
    const plans = [plan("old", "kai", 9), plan("new", "kai", 1), plan("loose", undefined, 5), plan("shop", "b", 2)];
    const open = [{ id: "q", planId: "new", status: "open" } as InboxItem];
    const t = towersOf(projects, plans, [run("r", "new", { status: "running", endedAt: undefined })], open, now);
    expect(t.map((x) => x.id)).toEqual(["kai", "b"]);
    expect(t[0].plans.map((p) => p.id)).toEqual(["new", "loose", "old"]);
    expect(t[0].floors[0]).toEqual({ id: "new", working: 1, waits: 1 });
    expect(t.reduce((a, x) => a + x.floors.length, 0)).toBe(plans.length);
  });
  it("an archived project has no house, the others keep their place and colour, and it is back while a run works in it", () => {
    const three: Project[] = [{ id: "kai", name: "kai" }, { id: "b", name: "Shop", archivedAt: "2026-12-16T00:00:00+00:00" }, { id: "c", name: "Docs" }];
    const all = towersOf([three[0], { ...three[1], archivedAt: "" }, three[2]], [plan("shop", "b")], [], [], now);
    const left = towersOf(three, [plan("shop", "b")], [], [], now);
    expect(left.map((x) => [x.id, x.slot])).toEqual([["kai", 0], ["c", 2]]);
    expect(left[1].colour).toBe(all[2].colour);
    expect(left.flatMap((x) => x.plans)).toEqual([]); // its plan does not move into the default's house
    expect(towersOf(three, [plan("shop", "b")], [run("r", "shop", { status: "running", endedAt: undefined })], [], now).map((x) => x.id)).toEqual(["kai", "b", "c"]);
  });
});

describe("XP", () => {
  it("equals the Office XP rules (office.ts xpAt) on the same records", () => {
    const p = plan("p1");
    const steps = [{ id: "p1_s1", planId: "p1", stepId: "s1", state: "done", updatedAt: iso(1), versions: [{ n: 1, state: "done", reply: "", at: iso(2), planVersion: 1 }] } as PlanStep];
    const checks = [run("c", "p1", { action: "step_check", stepId: "s1", startedAt: iso(3), endedAt: iso(2.5) })];
    const results = [{ id: "r1", kind: "result", planId: "p1", stepId: "s1", sessionId: "s-w", status: "closed", verdict: "done", title: "s1", createdAt: iso(3), answer: { choice: "Approve", text: "", at: iso(2) } } as unknown as InboxItem];
    const got = xpOfPlans([p], steps, checks, results, now).p1;
    const want = Object.values(xpAt(buildPlan(p, [], steps, checks, results, now), now)).reduce((a, r) => a + r.xp, 0);
    expect(got.xp).toBe(want);
    expect(got.xp).toBe(XP_BUILD + XP_FIRST + XP_CHECK + XP_FIRST);
    expect(got.week).toBe(got.xp);
  });
  it("the ship streak counts days in a row ending today or yesterday", () => {
    expect(streak(["2026-12-14", "2026-12-15", "2026-12-16"], now)).toBe(3);
    expect(streak(["2026-12-14", "2026-12-15"], now)).toBe(2);
    expect(streak(["2026-12-13"], now)).toBe(0);
  });
});
