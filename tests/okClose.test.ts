// OK, close (the owner, 2026-12-21: "the thread on personal tab need to close with ok when need me trigger, current I
// cannot close the need me thread"): a task that needs you shows one close button on its Home card and in its thread;
// running and done tasks do not; a task with no session yet cannot be closed.
import { describe, expect, it, vi } from "vitest";
import { createElement } from "react";
import { renderToString } from "react-dom/server";
import type { HomeTask, Thread } from "../web/src/personal";

vi.mock("../web/src/firebase", () => ({ db: {}, auth: { currentUser: null } }));
const { HomeView } = await import("../web/src/PersonalHome");

const task = (key: string, state: HomeTask["state"], f: Partial<HomeTask> = {}): HomeTask => ({
  key, sessionId: key, title: `task ${key}`, state, at: "2026-12-21T10:00:00Z", reply: "Pushed. Anything else?", machine: "PC", cwd: "K:/work", runs: [], ...f });
const talk = (sid: string): Thread => ({ sessionId: sid, cwd: "K:/work", first: "ok", turns: [{ n: 1, at: "", prompt: "end this", text: "Ended." }], read: [], wrote: [] });
const html = (tasks: HomeTask[], opened: string | null = null) =>
  renderToString(createElement(HomeView, { tasks, loading: false, opened, threads: Object.fromEntries(tasks.map((t) => [t.sessionId, talk(t.sessionId)])) }));
const okButtons = (h: string) => [...h.matchAll(/<button[^>]*data-mark="ok-close"[^>]*>([^<]*)</g)];
const cardOf = (h: string, key: string) => h.split("<li ").find((x) => x.includes(`data-task="${key}"`)) ?? "";

describe("OK, close", () => {
  const tasks = [task("n1", "needs"), task("n2", "needs"), task("r1", "running", { reply: "" }), task("d1", "done")];

  it("Home: the open needs-you card has one OK, close button; running and done cards have none", () => {
    const h = html(tasks);
    expect(okButtons(h).map((m) => m[1])).toEqual(["OK, close"]);
    expect(cardOf(h, "n1")).toContain('data-mark="ok-close"');
    for (const k of ["n2", "r1", "d1"]) expect(cardOf(h, k)).not.toContain('data-mark="ok-close"');
  });
  it("thread of a needs-you task: OK, close stands where Done stood", () => {
    const h = html(tasks, "n1");
    expect(okButtons(h)).toHaveLength(1);
    expect(h).not.toMatch(/>Done<\/button>/);
  });
  it("thread of a running task keeps Done, a done task keeps Open again; neither shows OK, close", () => {
    const run = html(tasks, "r1"), done = html(tasks, "d1");
    expect(run).toMatch(/>Done<\/button>/);
    expect(done).toMatch(/>Open again<\/button>/);
    expect(okButtons(run).length + okButtons(done).length).toBe(0);
  });
  it("a task with no session yet cannot be closed", () => {
    const h = html([task("s", "needs", { sessionId: "" })]);
    expect(okButtons(h)[0][0]).toContain("disabled");
  });
});
