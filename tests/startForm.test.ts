import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("../web/src/firebase", () => ({ db: {}, auth: { currentUser: null } }));
vi.mock("../web/src/data", async (importOriginal) => ({
  ...await importOriginal<typeof import("../web/src/data")>(),
  useProjects: () => [{ id: "p", name: "Example project" }],
  useProjectSettings: () => null,
}));
vi.mock("../web/src/runTarget", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../web/src/runTarget")>();
  const bridge = { name: "box", online: true, folders: [], providers: {
    claude: { ok: false, why: "no Claude CLI on this box", models: [] },
  } };
  return { ...actual, useRunTarget: () => ({ t: actual.resolve([bridge], {}, {}, "", true), setRaw: () => undefined, bridges: [bridge] }) };
});
vi.stubGlobal("window", { location: { search: "" } });
const { StartForm } = await import("../web/src/Runs");

describe("start form", () => {
  it("shows setup guidance and the project selector for a plan", () => {
    const html = renderToStaticMarkup(createElement(StartForm, { plan: true }));
    expect(html).toContain("install Claude Code");
    expect(html).toContain("WORK_ROOTS");
    expect(html).toContain('aria-label="The plan&#x27;s project"');
  });
  it("keeps the project selector for a session started from a project", () => {
    const html = renderToStaticMarkup(createElement(StartForm, { project: "p" }));
    expect(html).toContain('aria-label="The session&#x27;s project"');
    expect(html).toContain("Example project");
    expect(html).not.toContain("install Claude Code");
  });
});
