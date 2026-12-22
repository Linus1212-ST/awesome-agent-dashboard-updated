import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import type { Plan } from "../web/src/data";

vi.mock("../web/src/firebase", () => ({ db: {}, auth: { currentUser: null } }));
vi.stubGlobal("window", { location: { search: "" } });
const { PlanList } = await import("../web/src/Plans");
const { PlanSetupHints, resolve } = await import("../web/src/runTarget");

describe("plan list", () => {
  it("renders a selected plan as a keyboard-operable button separate from its menu", () => {
    const plan = { id: "p", title: "Test plan", current: 1, workType: "work", status: "open" } as Plan;
    const html = renderToStaticMarkup(createElement(PlanList, { plans: [plan], items: [], picked: "p", onPick: () => undefined }));
    expect(html).toMatch(/<button[^>]*data-plan-pick[^>]*aria-current="true"[^>]*>/);
    expect(html).toContain("Test plan");
    expect(html).toMatch(/<\/button><span class="more"/);
  });
  it("distinguishes loading from an empty list", () => {
    const props = { plans: [], items: [], onPick: () => undefined };
    expect(renderToStaticMarkup(createElement(PlanList, { ...props, loading: true }))).toContain("Loading plans");
    expect(renderToStaticMarkup(createElement(PlanList, props))).toContain("Start a plan");
  });
});

describe("plan setup guidance", () => {
  it("shows setup steps only for the missing prerequisites", () => {
    const bridge = { name: "pc", online: true, folders: [], providers: {
      claude: { ok: false, why: "no Claude CLI on this box", models: [] },
    } };
    const t = resolve([bridge], {}, {}, "", true);
    const html = renderToStaticMarkup(createElement(PlanSetupHints, { t, hasFolder: false }));
    expect(html).toContain("install Claude Code");
    expect(html).toContain("WORK_ROOTS");
    expect(html).toContain("restart the bridge");
    expect(renderToStaticMarkup(createElement(PlanSetupHints, { t, hasFolder: true }))).not.toContain("WORK_ROOTS");
    expect(renderToStaticMarkup(createElement(PlanSetupHints, { t: resolve([], {}, {}, "", true), hasFolder: false }))).toBe("");
  });
});
