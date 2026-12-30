// s7 Split and Present (the owner, 2026-12-14: "I need the personal or agent has a side by side two screens view mode,
// one is the office view, one is the working view to do demo and presentation first"; pick dec:741: "Split 50/50 +
// Present mode"): the mode steps and the tab the work pane shows.
import { afterEach, describe, expect, it, vi } from "vitest";
import { closeLast, openPopups } from "../web/src/Popup";
import { escapeMode, keptMode, readMode, splitClass, togglePresent, toggleSplit, workTab } from "../web/src/Split";

describe("split mode", () => {
  it("a saved value reads back; anything else is off", () => {
    expect(readMode("split")).toBe("split");
    expect(readMode("present")).toBe("present");
    expect(readMode(null)).toBe("off");
    expect(readMode("wide")).toBe("off");
  });
  it("the Split chip turns Split on, and off from Split or Present", () => {
    expect(toggleSplit("off")).toBe("split");
    expect(toggleSplit("split")).toBe("off");
    expect(toggleSplit("present")).toBe("off");
  });
  it("the Present row turns Present on from any mode; again goes back to Split", () => {
    expect(togglePresent("off")).toBe("present");
    expect(togglePresent("split")).toBe("present");
    expect(togglePresent("present")).toBe("split");
  });
  it("Escape leaves Present for Split and changes nothing else", () => {
    expect(escapeMode("present")).toBe("split");
    expect(escapeMode("split")).toBe("split");
    expect(escapeMode("off")).toBe("off");
  });
  it("the app class: none, split, split and present, or split and full", () => {
    expect(splitClass("off")).toBe("");
    expect(splitClass("split")).toBe(" split");
    expect(splitClass("present")).toBe(" split present");
    expect(splitClass("full")).toBe(" split full");
  });
});

// Office fullscreen (the owner, 2026-12-15: "add the office fullscreen commit and push it")
describe("office fullscreen", () => {
  it("Escape leaves Full for the mode it came from", () => {
    expect(escapeMode("full", "off")).toBe("off");
    expect(escapeMode("full", "split")).toBe("split");
    expect(escapeMode("full", "present")).toBe("present");
    expect(escapeMode("full", "full")).toBe("off");
  });
  it("Full is never kept in the browser: a reload opens the mode it came from", () => {
    expect(readMode("full")).toBe("off");
    expect(keptMode("full", "split")).toBe("split");
    expect(keptMode("full", "off")).toBe("off");
    expect(keptMode("present", "off")).toBe("present");
  });
  it("the Split chip turns Full off too", () => {
    expect(toggleSplit("full")).toBe("off");
  });
});

// one step out at a time (the owner, 2026-12-29: Escape closes the panel in the Office, the next one leaves the Office)
describe("what Escape closes before the Office", () => {
  afterEach(() => { vi.unstubAllGlobals(); openPopups.length = 0; });
  const page = (dialog: { close: () => void } | null) => vi.stubGlobal("document", { querySelector: () => dialog });
  const popup = (name: string, inside: string, closed: string[]) => openPopups.push({ box: { current: { closest: (s: string) => (s === inside ? {} : null) } as unknown as HTMLElement }, panel: true, close: () => closed.push(name) });
  it("the last opened panel of the Office, and nothing outside it", () => {
    const closed: string[] = []; page(null);
    expect(closeLast()).toBe(false);
    popup("run", ".split-office", closed); popup("window", ".split-office", closed); popup("page menu", "main", closed);
    expect(closeLast()).toBe(true);
    expect(closed).toEqual(["window"]);
  });
  it("the Start form before the panel under it, and its open list before the form", () => {
    const closed: string[] = []; page({ close: () => closed.push("form") });
    popup("panel", ".split-office", closed);
    expect(closeLast()).toBe(true);
    popup("list", "dialog[open]", closed);
    closeLast();
    expect(closed).toEqual(["form", "list"]);
  });
});

describe("the work pane's tab", () => {
  it("is the open tab when it is not Office", () => {
    expect(workTab("plans", "inbox")).toBe("plans");
    expect(workTab("inbox", undefined)).toBe("inbox");
  });
  it("is the last other tab when Office is open (the left pane shows Office already)", () => {
    expect(workTab("office", "plans")).toBe("plans");
    expect(workTab("office", "runs")).toBe("runs");
  });
  it("is Inbox when Office is open and no other tab was opened yet", () => {
    expect(workTab("office", undefined)).toBe("inbox");
  });
});
