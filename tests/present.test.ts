// Present 70/30 (the owner, 2026-12-16: "office at 70% view port, work area at 30% view port. the two window can resize
// and has responsive to the window"; "the work area will be a start a session tab, can choose project, plan, bridge,
// model, effort"; review 44c33a0a: "complete the functionals so this present view can send the message").
import { describe, expect, it } from "vitest";
import { pickFolder, sameThread, withPlanLine, type Thread } from "../web/src/Present";
import { clampShare, narrowStart, PRESENT_WIDE } from "../web/src/Split";

const bridge = { name: "Republic-Gamer", folders: [{ workType: "cc", path: "K:/Projects/Claude/cc" }, { workType: "labs", path: "K:/labs" }] };

describe("Present: the handle", () => {
  it("starts at 70/30 wide and 45 % high when narrow", () => {
    expect(PRESENT_WIDE).toBe(70);
    expect(narrowStart(844)).toBe(45);
    expect(narrowStart(640)).toBe(57); // a low phone: 366 px, so the Office shows its dock
    expect(narrowStart(300)).toBe(70);
  });
  it("keeps the Office between 40 and 85 % and the work side at 320 px or more", () => {
    expect(clampShare(70, false, 1920)).toBe(70);
    expect(clampShare(10, false, 1920)).toBe(40);
    expect(clampShare(99, false, 1920)).toBe(83); // 1920 - 332 px = 82.7 %: the work side keeps 320 px
    expect(clampShare(70, false, 1000)).toBe(67); // a small window: 1000 - 332 = 66.8 %
    expect(clampShare(70, false, 500)).toBe(40);  // too small for both floors: the Office keeps its 40 %
  });
  it("narrow: 20 to 70 % of the height", () => {
    expect(clampShare(5, true, 390)).toBe(20);
    expect(clampShare(90, true, 390)).toBe(70);
    expect(clampShare(45, true, 390)).toBe(45);
  });
});

describe("Present: where a session starts", () => {
  it("the plan's own folder when the plan lives on that bridge", () => {
    expect(pickFolder(bridge, { machine: "Republic-Gamer", cwd: "K:/Projects/gitHub/x", workType: "x" })).toBe("K:/Projects/gitHub/x");
  });
  it("else the bridge's folder of the plan's work type, else its first folder", () => {
    expect(pickFolder(bridge, { machine: "linux", cwd: "/srv/x", workType: "labs" })).toBe("K:/labs");
    expect(pickFolder(bridge, { machine: "linux", cwd: "/srv/x", workType: "none" })).toBe("K:/Projects/Claude/cc");
    expect(pickFolder(bridge)).toBe("K:/Projects/Claude/cc");
    expect(pickFolder({ name: "b", folders: [] })).toBe("");
  });
});

describe("Present: the thread", () => {
  const t: Thread = { box: "Republic-Gamer", folder: "K:/a", project: "kai", plan: "p1", sessionId: "s1", runs: [{ id: "r1", text: "hi" }] };
  it("the next message goes to the same session while bridge, project and plan stay", () => {
    expect(sameThread(t, "Republic-Gamer", "kai", "p1")).toBe(true);
  });
  it("a new bridge, project or plan, or no session yet, starts a new session", () => {
    expect(sameThread(t, "linux", "kai", "p1")).toBe(false);
    expect(sameThread(t, "Republic-Gamer", "other", "p1")).toBe(false);
    expect(sameThread(t, "Republic-Gamer", "kai", "")).toBe(false);
    expect(sameThread({ ...t, sessionId: undefined }, "Republic-Gamer", "kai", "p1")).toBe(false);
    expect(sameThread(null, "Republic-Gamer", "kai", "p1")).toBe(false);
  });
  it("the first message on a plan names the plan first; with no plan the words go as they are", () => {
    expect(withPlanLine("do it", { id: "p1", title: "Two views" })).toBe('This session works on plan p1 "Two views".\n\ndo it');
    expect(withPlanLine("do it")).toBe("do it");
  });
});
