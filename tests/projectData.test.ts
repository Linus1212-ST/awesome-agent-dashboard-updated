import { describe, expect, it } from "vitest";
import { capOf, defaultOf, deleteWhy, filterGroups, groupProjects, inUse, jobParts, nameWhy, partMode, partState, projectOf, shownPlans, sortJobs, usd2, type BigJob, type BigPart } from "../web/src/projectData";
import type { Plan, Project } from "../web/src/data";

// Plan 54825b10 s4: "A project management page: list, create, rename, set the default, move a plan, see each project's
// plans and KB count, with a search and filter box on top (search by plan title or id, filter by project and phase)."
const projects: Project[] = [{ id: "kai", name: "kai" }, { id: "choinao", name: "ChoiNao" }];
const plan = (id: string, title: string, f: Partial<Plan> = {}) => ({ id, title, machine: "PC", updatedAt: "2026-12-01T00:00:00Z", ...f }) as Plan;
const plans = [
  plan("0fc31c73aaaa", "Office warm theme for senior viewers", { project: "kai", updatedAt: "2026-12-16T00:00:00Z" }),
  plan("54825b100d79", "Project layer + manager session", { project: "kai", phase: "build", updatedAt: "2026-12-15T00:00:00Z" }),
  plan("b903c5dbbbbb", "Text-based game", { project: "choinao", phase: "optimize" }),
  plan("6d5d3d3bcccc", "KPI PWA with Excel reconciliation (lean)"), // made before projects: no project
  plan("deadbeefdddd", "A plan of a project that is gone", { project: "gone" }),
];
const recs = [
  { project: "kai", plan: "0fc31c73aaaa" }, { project: "kai", plan: "0fc31c73aaaa" }, { project: "kai", plan: "54825b100d79" },
  { project: "choinao", plan: "b903c5dbbbbb" }, { plan: "6d5d3d3bcccc" }, { project: "kai" },
];
const groups = groupProjects(projects, plans, recs, "kai");

describe("projects with their plans and KB counts", () => {
  it("puts every plan in exactly one project (wall 1)", () => {
    expect(shownPlans(groups)).toBe(plans.length);
    const seen = groups.flatMap((g) => g.plans.map((r) => r.plan.id));
    expect(new Set(seen).size).toBe(plans.length);
  });
  it("gives a plan with no project, or a project that is gone, to the default", () => {
    expect(groups[0].plans.map((r) => r.plan.id)).toEqual(["0fc31c73aaaa", "54825b100d79", "deadbeefdddd", "6d5d3d3bcccc"]);
    expect(projectOf({ project: "gone" }, ["kai"], "kai")).toBe("kai");
    expect(groupProjects(projects, plans, recs, "choinao")[1].plans.map((r) => r.plan.id)).toContain("6d5d3d3bcccc");
  });
  it("lists a project's plans newest first", () => {
    expect(groups[0].plans[0].plan.id).toBe("0fc31c73aaaa");
  });
  it("counts the KB records of each plan and each project; a record with no project counts for kai", () => {
    expect(groups[0].records).toBe(5);
    expect(groups[1].records).toBe(1);
    expect(groups[0].plans.map((r) => r.records)).toEqual([2, 1, 0, 1]);
  });
  it("reads a plan with no phase as explore", () => {
    expect(groups[0].plans[0].phase).toBe("explore");
    expect(groups[0].plans[1].phase).toBe("build");
  });
  it("names the default: the Settings one, else kai, else the first", () => {
    expect(defaultOf({ defaultProject: "choinao" }, projects)).toBe("choinao");
    expect(defaultOf({ defaultProject: "gone" }, projects)).toBe("kai");
    expect(defaultOf(null, [{ id: "x", name: "X" }])).toBe("x");
  });
});

describe("the search and filter box", () => {
  const f = (q: string, project = "", phase = "") => filterGroups(groups, { q, project, phase: phase as "" });
  it("with nothing typed shows every project, an empty one too", () => {
    const empty = groupProjects([...projects, { id: "new", name: "New" }], plans, recs, "kai");
    expect(filterGroups(empty, { q: "", project: "", phase: "" }).map((g) => g.project.id)).toEqual(["kai", "choinao", "new"]);
  });
  it("searches a plan by title, any case, every word", () => {
    expect(f("OFFICE warm").flatMap((g) => g.plans.map((r) => r.plan.id))).toEqual(["0fc31c73aaaa"]);
    expect(f("office game")).toEqual([]);
  });
  it("searches a plan by id", () => {
    expect(f("54825b10").flatMap((g) => g.plans.map((r) => r.plan.id))).toEqual(["54825b100d79"]);
  });
  it("filters by project", () => {
    expect(f("", "choinao").map((g) => g.project.id)).toEqual(["choinao"]);
  });
  it("filters by phase and hides the projects with no plan left", () => {
    expect(f("", "", "optimize").map((g) => [g.project.id, g.plans.length])).toEqual([["choinao", 1]]);
    expect(f("", "", "explore").map((g) => [g.project.id, g.plans.length])).toEqual([["kai", 3]]);
  });
  it("joins the three", () => {
    expect(shownPlans(f("layer", "kai", "build"))).toBe(1);
    expect(shownPlans(f("layer", "choinao", "build"))).toBe(0);
  });
});

describe("what the bridge would refuse is said on the page first", () => {
  it("Delete: never the default, never a project with plans, an empty one allowed", () => {
    expect(deleteWhy(groups[0])).toBe("refused: the default");
    expect(deleteWhy(groups[1])).toBe("refused: 1 plan, move them first");
    expect(deleteWhy({ ...groups[1], plans: [] })).toBe("");
  });
  it("a name: not empty, at most 80, not a second time (any case); a rename may keep its own", () => {
    expect(nameWhy("  ", projects)).toBe("A project needs a name.");
    expect(nameWhy("x".repeat(81), projects)).toBe("A project name is at most 80 characters.");
    expect(nameWhy("choinao", projects)).toBe("A project named choinao exists already.");
    expect(nameWhy("ChoiNao", projects, "choinao")).toBe("");
    expect(nameWhy("Phế Thổ", projects)).toBe("");
  });
  it("the cost cap: more than $0, at most $1000, two decimals", () => {
    expect(capOf("5")).toBe(5);
    expect(capOf("$7.505")).toBe(7.51);
    expect(capOf("1000")).toBe(1000);
    for (const bad of ["", "0", "-1", "1000.01", "five"]) expect(capOf(bad)).toBeNull();
    expect(usd2(1.2)).toBe("$1.20");
  });
});

describe("the big job card's words", () => {
  const part = (id: string, f: Partial<BigPart> = {}): BigPart => ({ id, title: id, mode: "fresh", state: "waiting", files: [], estimatePct: 20, needs: [], ...f });
  const job: BigJob = {
    id: "j1", title: "Build s4", machine: "PC", cap: 5, state: "on", costUsd: 1.24, createdAt: "2026-12-16T03:00:00Z", updatedAt: "2026-12-16T03:10:00Z",
    order: ["a", "b", "c", "d"],
    parts: {
      a: part("a", { state: "done", handoff: "C:\\data\\bigjobs\\j1\\a.md", costUsd: 0.84 }),
      b: part("b", { state: "running" }),
      c: part("c", { mode: "self", needs: ["a", "b"], peakContext: 180000 }),
      d: part("d", { state: "running" }),
    },
  };
  it("keeps the parts in the job's order", () => {
    expect(jobParts(job).map((p) => p.id)).toEqual(["a", "b", "c", "d"]);
  });
  it("says the mode: fresh, or self with its estimate and its real peak", () => {
    expect(partMode(job.parts.a)).toBe("fresh");
    expect(partMode(job.parts.c)).toBe("self (est. 20%, peak 18%)");
    expect(partMode({ ...job.parts.c, peakContext: null })).toBe("self (est. 20%)");
  });
  it("says the state: done with its handoff file, running beside which part, waiting for which", () => {
    expect(partState(job.parts.a, job)).toBe("done · handoff a.md");
    expect(partState(job.parts.b, job)).toBe("running beside d (no shared file)");
    expect(partState(job.parts.c, job)).toBe("waits for b");
    expect(partState(part("e", { state: "failed", why: "empty handoff", tries: 2 }), job)).toBe("failed: empty handoff (2 tries)");
  });
  it("lists the jobs that go on or ask first, then the newest", () => {
    const j = (id: string, state: BigJob["state"], createdAt: string) => ({ ...job, id, state, createdAt });
    expect(sortJobs([j("old-done", "done", "2026-12-01"), j("new-done", "done", "2026-12-20"), j("asks", "asks", "2026-12-02"), j("on", "on", "2026-12-10")]).map((x) => x.id))
      .toEqual(["on", "asks", "new-done", "old-done"]);
  });
});

describe("an archived project", () => {
  const list: Project[] = [{ id: "kai", name: "kai" }, { id: "old", name: "Old shop", archivedAt: "2026-12-16T00:00:00+00:00" }, { id: "back", name: "Back", archivedAt: "" }];
  it("is in no list new work picks from; one brought back is", () => {
    expect(inUse(list).map((p) => p.id)).toEqual(["kai", "back"]);
  });
  it("keeps its name taken, and says why", () => {
    expect(nameWhy("old shop", list)).toBe("A project named old shop exists already (archived).");
  });
});
