// s11 (the owner, 2026-12-14): Ctrl + Space opens the search popup; Ctrl + Backspace opens the item popup again,
// "Outside text boxes"; "Ctrl + Space only".
import { describe, expect, it } from "vitest";
import { isItemKey, isSearchKey, isTextBox, matches, nextAt } from "../web/src/keyNav";

const k = (o: Partial<{ key: string; code: string; ctrlKey: boolean; metaKey: boolean; altKey: boolean; target: unknown }>) =>
  ({ key: "", code: "", ctrlKey: false, metaKey: false, altKey: false, target: null, ...o }) as Parameters<typeof isItemKey>[0];
const el = (tagName: string, extra: Record<string, unknown> = {}) => ({ tagName, isContentEditable: false, ...extra }) as unknown as EventTarget;

describe("s11 keys", () => {
  it("Ctrl + Space is the search key; Ctrl + K and Cmd + Space are not", () => {
    expect(isSearchKey(k({ key: " ", code: "Space", ctrlKey: true }))).toBe(true);
    expect(isSearchKey(k({ key: "k", code: "KeyK", ctrlKey: true }))).toBe(false);
    expect(isSearchKey(k({ key: " ", code: "Space", metaKey: true }))).toBe(false);
    expect(isSearchKey(k({ key: " ", code: "Space" }))).toBe(false);
  });
  it("Ctrl + Backspace opens the items outside a text box and keeps word delete inside one", () => {
    expect(isItemKey(k({ key: "Backspace", ctrlKey: true, target: el("MAIN") }))).toBe(true);
    expect(isItemKey(k({ key: "Backspace", ctrlKey: true, target: el("BUTTON") }))).toBe(true);
    expect(isItemKey(k({ key: "Backspace", ctrlKey: true, target: el("INPUT", { type: "checkbox" }) }))).toBe(true);
    expect(isItemKey(k({ key: "Backspace", ctrlKey: true, target: el("TEXTAREA") }))).toBe(false);
    expect(isItemKey(k({ key: "Backspace", ctrlKey: true, target: el("INPUT", { type: "search" }) }))).toBe(false);
    expect(isItemKey(k({ key: "Backspace", ctrlKey: true, target: el("DIV", { isContentEditable: true }) }))).toBe(false);
    expect(isItemKey(k({ key: "Backspace", target: el("MAIN") }))).toBe(false);
    expect(isTextBox(null)).toBe(false);
  });
  it("search holds every word in any order; arrows go around the ends", () => {
    expect(matches("UI/UX agent for the dashboard", "dash agent")).toBe(true);
    expect(matches("UI/UX agent for the dashboard", "dash plan")).toBe(false);
    expect(matches("anything", "  ")).toBe(true);
    expect(nextAt(2, 3, 1)).toBe(0);
    expect(nextAt(0, 3, -1)).toBe(2);
    expect(nextAt(0, 0, 1)).toBe(0);
  });
});

describe("Ctrl + Up and Down scroll one screen", () => {
  it("Ctrl + Up is -1, Ctrl + Down is 1; one-line boxes scroll, text areas keep the cursor move (\"One-line boxes scroll\")", async () => {
    const { pageKey } = await import("../web/src/keyNav");
    expect(pageKey(k({ key: "ArrowUp", ctrlKey: true, target: el("MAIN") }))).toBe(-1);
    expect(pageKey(k({ key: "ArrowDown", ctrlKey: true, target: el("BUTTON") }))).toBe(1);
    expect(pageKey(k({ key: "ArrowDown", target: el("MAIN") }))).toBe(0);
    expect(pageKey(k({ key: "ArrowDown", ctrlKey: true, target: el("TEXTAREA") }))).toBe(0);
    expect(pageKey(k({ key: "ArrowUp", ctrlKey: true, target: el("INPUT", { type: "search" }) }))).toBe(-1);
    expect(pageKey(k({ key: "ArrowDown", ctrlKey: true, target: el("INPUT", { type: "text" }) }))).toBe(1);
    expect(pageKey(k({ key: "ArrowDown", ctrlKey: true, target: el("DIV", { isContentEditable: true }) }))).toBe(0);
  });
});

describe("a lone Alt leaves a text box", () => {
  it("Alt down and up in a text box: out; Alt + a key, or outside a box, or AltGr: no", async () => {
    const { loneAlt } = await import("../web/src/keyNav");
    const box = el("TEXTAREA"), main = el("MAIN");
    let a = loneAlt(); a.down(k({ key: "Alt", altKey: true, target: box })); expect(a.up(k({ key: "Alt", target: box }))).toBe(true);
    a = loneAlt(); a.down(k({ key: "Alt", altKey: true, target: box })); a.down(k({ key: "d", altKey: true, target: box })); expect(a.up(k({ key: "Alt", target: box }))).toBe(false);
    a = loneAlt(); a.down(k({ key: "Alt", altKey: true, target: main })); expect(a.up(k({ key: "Alt", target: main }))).toBe(false);
    a = loneAlt(); a.down(k({ key: "Alt", altKey: true, ctrlKey: true, target: box })); expect(a.up(k({ key: "Alt", target: box }))).toBe(false);
  });
});
