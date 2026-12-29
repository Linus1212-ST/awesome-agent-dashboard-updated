import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { BRIDGE_COLOURS, LABEL_MAX, NO_BRIDGE_COLOUR, cleanLabel, lookFor, looksOf } from "../web/src/look";
import { TurnRow, tick } from "../web/src/TurnRow";
import type { InboxItem } from "../web/src/data";

// the owner, 2026-12-08: "the bridge need a name and each bridge need a color, via that color then which agent run on
// which bridge will need to have that bridge color"
describe("bridge name and colour", () => {
  it("every bridge has a colour and no two share one, with or without a pick", () => {
    const looks = looksOf([{ name: "WIN" }, { name: "linux", color: BRIDGE_COLOURS[0] }, { name: "mac" }]);
    const colours = Object.values(looks).map((l) => l.colour);
    expect(new Set(colours).size).toBe(3);
    expect(looks.linux).toMatchObject({ colour: BRIDGE_COLOURS[0], own: true });
    expect(looks.mac.colour).toBe(BRIDGE_COLOURS[1]); // the first free one, in name order
    expect(looks.WIN.own).toBe(false);
  });
  it("the shown name is the owner's, else the registered name; the id never changes", () => {
    const looks = looksOf([{ name: "DESKTOP-1", label: "  Game   PC " }, { name: "linux", label: "" }]);
    expect(looks["DESKTOP-1"]).toMatchObject({ name: "DESKTOP-1", label: "Game PC" });
    expect(looks.linux.label).toBe("linux");
    expect(cleanLabel("x".repeat(60)).length).toBe(LABEL_MAX);
  });
  it("a colour that is not a colour is not used; a name no bridge has is grey", () => {
    expect(looksOf([{ name: "a", color: "red; x" }]).a).toMatchObject({ colour: BRIDGE_COLOURS[0], own: false });
    expect(lookFor({}, "gone")).toMatchObject({ label: "gone", colour: NO_BRIDGE_COLOUR });
  });
  it("a bridge's own colour does not move when another bridge registers", () => {
    const one = looksOf([{ name: "b", color: "#e86a9a" }]), two = looksOf([{ name: "a" }, { name: "b", color: "#E86A9A" }]);
    expect(two.b.colour).toBe(one.b.colour);
  });
});

// the owner, 2026-12-08: "make a \"Details\" button which clicked will show a popup with full details of the inbox like
// in the inbox screen"
describe("Office line: Details", () => {
  const item = { id: "r1", kind: "result", title: "r", text: "done", files: [], cwd: "", status: "open", createdAt: "2026-12-08T00:00:00Z", options: [] } as unknown as InboxItem;
  const x = { id: "r1", kind: "result" as const, s: "abc", title: "r", a: 0 } as never;
  const acts = { answer: async () => undefined, approve: async () => undefined };
  it("a waiting line has Details when the screen can open it, and none when it cannot", () => {
    const withIt = renderToStaticMarkup(createElement(TurnRow, { x, turn: { items: [item], onDetails: () => undefined, acts } }));
    expect(withIt).toContain('data-act="details"');
    expect(renderToStaticMarkup(createElement(TurnRow, { x, turn: { items: [item], acts } }))).not.toContain('data-act="details"');
  });
});

// the owner, 2026-12-27: "In the office view when need review but no show the body or what need to review, add the body
// with the approve/reject/functional buttons at the end of the scroll"
describe("Office line: a review shows its body, buttons at the end", () => {
  const item = { id: "r2", kind: "result", title: "Built the floor", text: "## What was done\n\n- the floor rows load in 40 ms", files: ["K:/x/a.ts"],
    cwd: "", status: "open", createdAt: "2026-12-27T00:00:00Z", options: [] } as unknown as InboxItem;
  const x = { id: "r2", kind: "result" as const, s: "abc", title: "Built the floor", a: 0 } as never;
  const acts = { answer: async () => undefined, approve: async () => undefined };
  it("the work, then Approve, Reject, Mark reviewed and Open in Inbox after it", () => {
    const html = renderToStaticMarkup(createElement(TurnRow, { x, turn: { items: [item], onOpen: () => undefined, acts } }));
    const body = html.indexOf("the floor rows load in 40 ms"), file = html.indexOf("a.ts");
    const at = ['data-act="approve"', 'data-act="reject"', 'data-act="reviewed"', "Open in Inbox"].map((k) => html.indexOf(k));
    expect(body).toBeGreaterThan(-1); expect(file).toBeGreaterThan(-1);
    for (const k of at) expect(k).toBeGreaterThan(Math.max(body, file));
  });
});

// the owner, 2026-12-29: the options as a list where the whole row can be ticked, as a chat asks, and buttons that say what they do
describe("Office line: a question's options are rows to tick", () => {
  const item = (o: object) => ({ id: "q1", kind: "question", title: "Which checks?", text: "", files: [], cwd: "", status: "open", createdAt: "2026-12-28T00:00:00Z",
    options: [{ label: "Unit tests", detail: "40 seconds" }, { label: "Type check" }], recommended: 0, ...o }) as unknown as InboxItem;
  const x = { id: "q1", kind: "question" as const, s: "abc", title: "Which checks?", a: 0 } as never;
  const acts = { answer: async () => undefined, approve: async () => undefined };
  const html = (i: InboxItem) => renderToStaticMarkup(createElement(TurnRow, { x, turn: { items: [i], onOpen: () => undefined, acts } }));
  it("one pick is a radio, several are checkboxes, each inside its own label; nothing ticked: Send is off", () => {
    const one = html(item({})), many = html(item({ multi: true }));
    expect(one.match(/<label class="ask-opt"[^>]*><input type="radio"/g)).toHaveLength(2);
    expect(many.match(/<label class="ask-opt"[^>]*><input type="checkbox"/g)).toHaveLength(2);
    expect(one).toMatch(/<button[^>]*disabled=""[^>]*data-act="send"/);
    expect(one).toContain("40 seconds");
  });
  it("a saved answer shows ticked, and Send is on; a question with no options takes your own words here", () => {
    const saved = html(item({ multi: true, draft: { choice: "Unit tests, Type check", text: "", at: "" } }));
    expect(saved.match(/checked=""/g)).toHaveLength(2);
    expect(saved).not.toMatch(/disabled=""[^>]*data-act="send"/);
    expect(html(item({ options: [] }))).toContain('placeholder="Your answer"');
  });
  it("a press: several picks keep the asked order, one pick is replaced, a second press clears it", () => {
    expect(tick(["a", "b", "c"], ["c"], "a", true)).toEqual(["a", "c"]);
    expect(tick(["a", "b", "c"], ["a", "c"], "a", true)).toEqual(["c"]);
    expect(tick(["a", "b"], ["a"], "b")).toEqual(["b"]);
    expect(tick(["a", "b"], ["b"], "b")).toEqual([]);
  });
});
