// s5 (plan 320158045dcd43998eaf): Home is "one list, needs-you first" (dec:738): needs you, running, done; and the thread's
// context strip (folder, files read and written, the first ask, the session id).
import { describe, expect, it } from "vitest";
import { contextStrip, countLine, homeOrder, homeTasks, liveLine, type HomeTask, type PersonalMark } from "../web/src/personal";
import type { Run, Session } from "../web/src/data";

const run = (id: string, f: Partial<Run>): Run => ({ id, machine: "K", status: "done", action: "message", createdAt: "2026-12-14T09:00:00Z", personal: true, ...f });
const ses = (id: string, f: Partial<Session> = {}): Session => ({ id, machine: "K", cwd: "K:/home", title: `title ${id}`, lastReply: "", lastAt: "2026-12-14T09:00:00Z", ...f }) as Session;
const mark = (sid: string, f: Partial<PersonalMark> = {}): PersonalMark => ({ id: sid, sessionId: sid, personal: true, ...f });

describe("Home list", () => {
  const now = new Date("2026-12-14T12:00:00Z");
  const marks = [mark("d1", { done: true, doneAt: "2026-12-14T10:00:00Z" }), mark("r1"), mark("n1"), mark("n2"), mark("gone", { personal: false })];
  const sessions = [ses("d1"), ses("r1"), ses("n1", { lastReply: "Send as is, or soften the tone?" }), ses("n2", { lastReply: "Tue 9:00 or Thu 14:00?" }), ses("gone")];
  const runs = [
    run("a", { sessionId: "d1", endedAt: "2026-12-14T09:30:00Z" }),
    run("b", { sessionId: "r1", status: "running", startedAt: "2026-12-14T11:50:00Z" }),
    run("c", { sessionId: "n1", endedAt: "2026-12-14T11:40:00Z" }),
    run("e", { sessionId: "n2", endedAt: "2026-12-14T11:55:00Z" }),
    run("f", { sessionId: "gone", personal: false }),
    run("s", { action: "start", status: "new", prompt: "Sum December card spend\nmore", createdAt: "2026-12-14T11:59:00Z" }),
  ];
  const tasks = homeTasks(marks, sessions, runs);

  it("orders needs you first (longest waiting first), then running (newest first), then done", () => {
    expect(tasks.map((t) => [t.key, t.state])).toEqual([["n1", "needs"], ["n2", "needs"], ["s", "running"], ["r1", "running"], ["d1", "done"]]);
  });
  it("shows the last reply as the question, and leaves out a task moved to Agent", () => {
    expect(tasks[0].reply).toBe("Send as is, or soften the tone?");
    expect(tasks.some((t) => t.key === "gone")).toBe(false);
    expect(tasks.find((t) => t.key === "s")?.title).toBe("Sum December card spend");
  });
  it("counts the line", () => {
    expect(countLine(tasks, now)).toBe("2 need you · 2 running · 1 done today");
    expect(countLine([], now)).toBe("nothing open");
  });
  it("a done task with a new message runs again, a failed one needs you with its error", () => {
    const t = homeTasks([mark("x", { done: true })], [ses("x")], [run("m", { sessionId: "x", status: "waiting" })]);
    expect(t[0].state).toBe("running");
    const f = homeTasks([mark("y")], [ses("y")], [run("m", { sessionId: "y", status: "failed", error: "boom" })]);
    expect([f[0].state, f[0].reply]).toEqual(["needs", "Failed: boom"]);
  });
  it("Q11: a local-model run from Personal is a task, running while it runs and done after (no session to continue)", () => {
    const going = homeTasks([], [], [run("L", { action: "local", status: "running", prompt: "Sum the bills", startedAt: "2026-12-14T11:00:00Z" })]);
    expect([going[0].key, going[0].state, going[0].title]).toEqual(["L", "running", "Sum the bills"]);
    const ended = homeTasks([], [], [run("L", { action: "local", status: "done", prompt: "Sum the bills", endedAt: "2026-12-14T11:05:00Z" })]);
    expect([ended[0].state, ended[0].at]).toEqual(["done", "2026-12-14T11:05:00Z"]);
    expect(homeTasks([], [], [run("L", { action: "local", personal: false })])).toEqual([]);
  });
  it("keeps the order whatever order it is given", () => {
    const shuffled = [...tasks].reverse() as HomeTask[];
    expect(homeOrder(shuffled).map((t) => t.key)).toEqual(tasks.map((t) => t.key));
  });
  it("the running line is the headline, else the last streamed line", () => {
    expect(liveLine(run("h", { headline: { now: "reading page 4 of 9", at: "x" } }), "older")).toBe("reading page 4 of 9");
    expect(liveLine(run("h", {}), "one\n212 of 640 files renamed\n")).toBe("212 of 640 files renamed");
  });
});

describe("context strip", () => {
  it("lists folder, read, wrote, first ask, session, started", () => {
    const s = contextStrip({ cwd: "K:/Personal/home", read: ["K:/Personal/home/landlord-email.eml"], wrote: ["K:/Personal/home/draft-reply.md"],
      first: "Draft a reply to the landlord", sessionId: "7f3a" }, "10:02");
    expect(s.map((x) => [x.k, x.v])).toEqual([["folder", "K:/Personal/home"], ["read", "landlord-email.eml"], ["wrote", "draft-reply.md"],
      ["first ask", "Draft a reply to the landlord"], ["session", "7f3a"], ["started", "10:02"]]);
  });
  it("names at most 3 files and counts the rest; leaves out empty parts", () => {
    const s = contextStrip({ cwd: "", read: ["a/1", "a/2", "b\\3", "c/4", "c/5"], wrote: [], first: "", sessionId: "s" });
    expect(s.map((x) => x.k)).toEqual(["read", "session"]);
    expect(s[0].v).toBe("1, 2, 3 +2");
    expect(s[0].full).toHaveLength(5);
  });
});
