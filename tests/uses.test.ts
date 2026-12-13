// s9 use counter (the owner's pick: "Usage counter + walkthrough", "no content stored, only names and times").
import { describe, expect, it } from "vitest";
import { countTab, countUse, idless, nameOf, take } from "../web/src/uses";

const el = (o: { cls?: string[]; data?: Record<string, string>; tag?: string; sec?: string }) =>
  ({
    classList: Object.assign([...(o.cls ?? [])], { contains: (c: string) => (o.cls ?? []).includes(c) }),
    dataset: o.data ?? {},
    tagName: (o.tag ?? "button").toUpperCase(),
    closest: (s: string) => (s === "[data-sec]" && o.sec ? { dataset: { sec: o.sec } } : null),
  }) as unknown as Element;

describe("use names", () => {
  it("are made of the tab, the section id and the kind of thing pressed, never its text", () => {
    expect(nameOf(el({ cls: ["sec-head"], sec: "plan.part.steps" }), "middle", "plans")).toBe("plans|plan.part.steps|fold");
    expect(nameOf(el({ cls: ["primary"], data: { act: "msg" } }), "popup", "office")).toBe("office|popup|msg");
    expect(nameOf(el({ cls: ["pill", "start-btn"] }), "top", "inbox")).toBe("inbox|top|pill.start-btn");
    expect(nameOf(el({ tag: "a" }), "left", "runs")).toBe("runs|left|a");
  });
  it("write long ids as * and drop any other mark", () => {
    expect(idless("plans|plan.5061060a493541c9ab36.message|fold")).toBe("plans|plan.*.message|fold");
    expect(idless('inbox|x "<b>" é|y')).toBe("inbox|xb|y");
  });
});

describe("counts", () => {
  it("add up per name, keep the first and last time, and empty when taken", () => {
    take();
    countTab("plans");
    countTab("plans"); // the same tab again is no new open
    countUse("plans|plan.part.steps|fold", "2026-12-14T10:00:00.000Z");
    countUse("plans|plan.part.steps|fold", "2026-12-14T10:05:00.000Z");
    const t = take()!;
    expect(t.counts).toEqual({ "tab|plans": 1, "plans|plan.part.steps|fold": 2 });
    expect(t.to).toBe("2026-12-14T10:05:00.000Z");
    expect(take()).toBeNull();
  });
});
