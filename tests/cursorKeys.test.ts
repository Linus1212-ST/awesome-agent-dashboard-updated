// The owner (2026-12-14), pick "Vim symbols with Alt": Alt + 6 / 4 line start / end, Alt + G / Alt + Shift + G box top / end.
import { describe, expect, it } from "vitest";
import { cursorAt, cursorKey } from "../web/src/keyNav";

const el = (tagName: string, extra: Record<string, unknown> = {}) => ({ tagName, isContentEditable: false, ...extra }) as unknown as EventTarget;
const k = (code: string, o: Partial<{ altKey: boolean; shiftKey: boolean; ctrlKey: boolean; target: EventTarget }> = {}) =>
  ({ key: "", code, ctrlKey: false, metaKey: false, altKey: true, shiftKey: false, target: el("TEXTAREA"), ...o }) as Parameters<typeof cursorKey>[0];

describe("vim cursor keys", () => {
  it("maps the four keys in a text box, Shift selects for 6 and 4", () => {
    expect(cursorKey(k("Digit6"))).toEqual({ to: "lineStart", select: false });
    expect(cursorKey(k("Digit4", { shiftKey: true }))).toEqual({ to: "lineEnd", select: true });
    expect(cursorKey(k("KeyG"))).toEqual({ to: "boxStart", select: false });
    expect(cursorKey(k("KeyG", { shiftKey: true }))).toEqual({ to: "boxEnd", select: false });
  });
  it("does nothing outside a text box, without Alt, with AltGr, or in a select", () => {
    expect(cursorKey(k("Digit6", { target: el("MAIN") }))).toBeNull();
    expect(cursorKey(k("Digit6", { altKey: false }))).toBeNull();
    expect(cursorKey(k("Digit6", { ctrlKey: true }))).toBeNull();
    expect(cursorKey(k("Digit6", { target: el("SELECT") }))).toBeNull();
    expect(cursorKey(k("KeyX"))).toBeNull();
  });
  it("finds line and box ends", () => {
    const t = "ab\ncdef\ng";
    expect(cursorAt(t, 5, "lineStart")).toBe(3);
    expect(cursorAt(t, 5, "lineEnd")).toBe(7);
    expect(cursorAt(t, 3, "lineStart")).toBe(3);
    expect(cursorAt(t, 9, "lineEnd")).toBe(9);
    expect(cursorAt(t, 5, "boxStart")).toBe(0);
    expect(cursorAt(t, 0, "boxEnd")).toBe(9);
  });
});
