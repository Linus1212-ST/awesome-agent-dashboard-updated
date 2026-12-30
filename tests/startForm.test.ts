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
  it("over the Office the picks and the start button sit in the text's own box; elsewhere the order stays", () => {
    const at = (html: string, k: string) => html.indexOf(k);
    const office = renderToStaticMarkup(createElement(StartForm, { office: true })), page = renderToStaticMarkup(createElement(StartForm, {}));
    const inBox = office.slice(at(office, "oo-box"), at(office, "Keep the session"));
    expect(at(inBox, "<textarea")).toBeLessThan(at(inBox, 'data-mark="project"'));
    expect(inBox).toContain("No project");
    expect(at(inBox, "Where it runs")).toBeLessThan(at(inBox, "Start session"));
    expect(office).not.toContain('data-mark="run-target"');
    expect(office.match(/class="primary"/g)).toHaveLength(1);
    expect(at(page, 'data-mark="run-target"')).toBeLessThan(at(page, "<textarea"));
    expect(page).not.toContain("oo-pill");
  });
});
