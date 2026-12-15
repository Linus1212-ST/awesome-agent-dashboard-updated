// s8 (the owner, 2026-12-14): "when hold tab I want all section folded, then with this the normal tab will move inside
// the section" (dec:741); picks (dec:742) "Stay folded" and "Back to its first control".
import { describe, expect, it } from "vitest";
import { arrowPage, badges, digitKey, firstNotDone, stepIndex, isPlainTab, loopAt, numberKey, pageStep, pages, tabHolder } from "../web/src/keyNav";

const k = (o: Partial<{ key: string; code: string; ctrlKey: boolean; metaKey: boolean; altKey: boolean; shiftKey: boolean; repeat: boolean }>) =>
  ({ key: "Tab", code: "Tab", ctrlKey: false, metaKey: false, altKey: false, shiftKey: false, repeat: false, ...o });

describe("hold Tab", () => {
  it("a quick tap is a plain Tab", () => {
    const h = tabHolder(300);
    expect(h.down(k({}), 0)).toBe("tap");
    expect(h.tick(120)).toBe(false);
    expect(h.up(k({}))).toBe("tap");
  });
  it("past 300 ms it is a hold, by the timer or by a key repeat", () => {
    const t = tabHolder(300);
    expect(t.down(k({}), 0)).toBe("tap");
    expect(t.tick(300)).toBe(true);
    expect(t.down(k({ repeat: true }), 330)).toBe("held");
    expect(t.up(k({}))).toBe("hold");
    const r = tabHolder(300);
    r.down(k({}), 0);
    expect(r.down(k({ repeat: true }), 250)).toBe("wait"); // an early repeat never moves the focus
    expect(r.down(k({ repeat: true }), 310)).toBe("hold");
    expect(r.tick(320)).toBe(false); // the hold starts once
  });
  it("Shift + Tab counts; Ctrl, Alt or Cmd + Tab and other keys do not", () => {
    expect(isPlainTab(k({ shiftKey: true }))).toBe(true);
    for (const m of ["ctrlKey", "altKey", "metaKey"]) expect(isPlainTab(k({ [m]: true }))).toBe(false);
    expect(tabHolder().down(k({ key: "a", code: "KeyA" }), 0)).toBe(null);
  });
  it("a new press after the key went up starts again", () => {
    const h = tabHolder(300);
    h.down(k({}), 0); h.tick(300); h.up(k({}));
    expect(h.down(k({}), 1000)).toBe("tap");
    expect(h.tick(1100)).toBe(false);
  });
});

describe("number badges", () => {
  it("page order gets 1 to 9; the tenth section is 1 on page 2 (Q8: 1 to 9 as one page)", () => {
    const secs = Array.from({ length: 11 }, (_, i) => `s${i}`);
    const b = badges(secs);
    expect(b.length).toBe(9);
    expect(b[0]).toEqual(["s0", 1]);
    expect(b[8]).toEqual(["s8", 9]);
    expect(badges(secs, 1)).toEqual([["s9", 1], ["s10", 2]]);
    expect(badges(["top", "a"])).toEqual([["top", 1], ["a", 2]]);
    expect([pages(0), pages(9), pages(10), pages(19)]).toEqual([1, 1, 2, 3]);
  });
  it("a step list opens at the first step not done; sections that are no step are passed over", () => {
    expect(firstNotDone([null, null, "done", "done", "running", "next"])).toBe(4);
    expect(firstNotDone([null, "done", "done"])).toBe(-1); // all done: page 1
    expect(Math.floor(firstNotDone([...Array(57).fill("done"), "next", ...Array(42).fill("next")]) / 9)).toBe(6); // 100 steps: page 7
  });
  it("B: s and a number find a step by its id; digits 0 to 9 type, Ctrl + digit does not", () => {
    const ids = [null, null, "s1", "s2", "s58"];
    expect(stepIndex(ids, "s58")).toBe(4);
    expect(stepIndex(ids, "S2")).toBe(3);
    expect(stepIndex(ids, "s5")).toBe(-1);
    expect(digitKey(k({ key: "0", code: "Digit0" }))).toBe("0");
    expect(digitKey(k({ key: "7", code: "Numpad7" }))).toBe("7");
    expect(digitKey(k({ key: "1", code: "Digit1", ctrlKey: true }))).toBe("");
  });
  it("Left and Right turn the page, round the ends; other keys and Ctrl + arrow do not", () => {
    expect(pageStep(0, 11, 1)).toBe(1);
    expect(pageStep(1, 11, 1)).toBe(0);
    expect(pageStep(0, 11, -1)).toBe(1);
    expect(pageStep(0, 6, 1)).toBe(0);
    expect(arrowPage(k({ key: "ArrowRight" }))).toBe(1);
    expect(arrowPage(k({ key: "ArrowLeft" }))).toBe(-1);
    expect(arrowPage(k({ key: "ArrowDown" }))).toBe(0);
    expect(arrowPage(k({ key: "ArrowRight", ctrlKey: true }))).toBe(0);
  });
  it("1 to 9 on the top row and the number pad; 0, letters and Alt + number are not picks", () => {
    expect(numberKey(k({ key: "3", code: "Digit3" }))).toBe(3);
    expect(numberKey(k({ key: "9", code: "Numpad9" }))).toBe(9);
    expect(numberKey(k({ key: "0", code: "Digit0" }))).toBe(0);
    expect(numberKey(k({ key: "a", code: "KeyA" }))).toBe(0);
    expect(numberKey(k({ key: "1", code: "Digit1", altKey: true }))).toBe(0); // Alt + 1 / 2 stay the plan page tabs
  });
});

describe("plain Tab inside the open section", () => {
  it("Tab on the last control goes back to the first (Back to its first control)", () => {
    expect(loopAt(0, 3, false)).toBe(1);
    expect(loopAt(2, 3, false)).toBe(0);
  });
  it("Shift + Tab on the first goes to the last", () => {
    expect(loopAt(0, 3, true)).toBe(2);
    expect(loopAt(2, 3, true)).toBe(1);
  });
  it("from outside the list Tab goes to the first, Shift + Tab to the last; no control gives -1", () => {
    expect(loopAt(-1, 4, false)).toBe(0);
    expect(loopAt(-1, 4, true)).toBe(3);
    expect(loopAt(0, 1, false)).toBe(0);
    expect(loopAt(-1, 0, false)).toBe(-1);
  });
});
