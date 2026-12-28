// Office tags (the owner, 2026-12-27: "shorten it and show better tag", "A. 3 key words of the title") and the auto sky
// ("check for the weather and time auto regconize and auto change, still keep the manual to override it", "A. Until you press Auto").
import { beforeEach, describe, expect, it } from "vitest";
import { keyWords, shortName } from "../web/src/office3d/model";

describe("tag names", () => {
  it("house names lose bracket text and keep at most 3 words", () => {
    expect(shortName("hayaku (desktop avatar)")).toBe("hayaku");
    expect(shortName("Đoàn tàu (train story)")).toBe("Đoàn tàu");
    expect(shortName("Phế Thổ Tactics")).toBe("Phế Thổ Tactics");
  });
  it("walker names are 3 key words, no id, every Continue/Answered prefix off", () => {
    expect(keyWords("the tags and run/project/plan name display is too narrow")).toBe("Tags project plan");
    expect(keyWords("Continue: Answered: Office tags: which look -> A. Frosted glass")).toBe("Office tags look");
    expect(keyWords("the and of")).toBe("The and of");
  });
});

describe("sky modes", () => {
  const mem = () => { const m = new Map<string, string>(); return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), removeItem: (k: string) => void m.delete(k), clear: () => m.clear() }; };
  beforeEach(() => { Object.assign(globalThis, { localStorage: mem(), sessionStorage: mem(), document: { documentElement: { dataset: {} as Record<string, string> } } }); });
  it("a hand pick holds until Auto, Auto falls back to the clock and Clear with no place", async () => {
    const s = await import("../web/src/office3d/styles");
    expect(s.todMode()).toBe("auto"); expect(s.wxMode()).toBe("auto"); expect(s.wxNow()).toBe("clear");
    s.setTod("night"); expect(s.todMode()).toBe("night"); expect(s.todNow()).toBe("night");
    s.setWx("snow"); expect(s.wxNow()).toBe("snow"); expect(localStorage.getItem("aad.office.wxpick")).toBe("snow");
    s.setTod("auto"); expect(s.todMode()).toBe("auto"); const h = new Date().getHours(); expect(s.todNow()).toBe(h >= 6 && h < 18 ? "noon" : "night");
    sessionStorage.setItem("aad.office.tod", "noon"); expect(s.todNow()).toBe("noon");   // a check's forced value wins for its tab
    expect((document.documentElement.dataset as Record<string, string>).owSky).toMatch(/^(noon|night)-(clear|rain|snow)$/);
  });
});
