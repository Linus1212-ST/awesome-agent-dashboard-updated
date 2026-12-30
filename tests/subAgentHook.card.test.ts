import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { HookBody, OLD_BRIDGE, hookHeader, type HookState } from "../web/src/SubAgentHook";

// the owner, 2026-12-30: "Create the copy button in right panel first." (bridge agentcap.py, POST /hooks)
const EVENTS = ["PreToolUse", "PostToolUse", "PostToolUseFailure", "SubagentStart", "SubagentStop"];
const base: HookState = { file: "C:/Users/x/.claude/settings.json", command: "py -m agent_bridge.agentcap", installed: false,
  missing: EVENTS, other: [], on: true, maxHand: 3, maxThink: 1, helpers: ["Explore", "web-fetch"], error: "" };
const noop = () => {};
const body = (st: HookState | null, more: Partial<{ old: boolean; error: string; ask: boolean }> = {}) =>
  renderToStaticMarkup(createElement(HookBody, { box: "pc", st, old: false, error: "", ask: false, busy: false,
    onAsk: noop, onCopy: noop, onCancel: noop, ...more }));

describe("sub agent hook section", () => {
  it("header words: copied, not copied, older copy, bridge too old, reading", () => {
    expect(hookHeader(base, false, "")).toBe("not copied");
    expect(hookHeader({ ...base, installed: true, missing: [] }, false, "")).toBe("copied");
    expect(hookHeader({ ...base, other: ["old -m agentcap"] }, false, "")).toBe("older copy");
    expect(hookHeader(null, true, "")).toBe("bridge too old");
    expect(hookHeader(null, false, "")).toBe("reading");
    expect(hookHeader(null, false, "boom")).toBe("not read");
  });
  it("not copied: the limits, the switch, the file and the copy button; the confirm comes on the second step", () => {
    const html = body(base);
    expect(html).toContain("At most 3 Opus sub agents and 1 Fable sub agent at one time");
    expect(html).toContain("Switch: on (Settings, Runs)");
    expect(html).toContain(base.file);
    expect(html).toContain("data-subhook-copy");
    expect(html).not.toContain("Copy now");
    const asked = body(base, { ask: true });
    expect(asked).toContain("Copy now");
    expect(asked).toContain("Cancel");
    expect(asked).not.toContain("data-subhook-copy");
  });
  it("copied: no button; an older bridge: its line and no button", () => {
    expect(body({ ...base, installed: true, missing: [], on: false })).not.toContain("button");
    expect(body({ ...base, on: false })).toContain("Switch: off");
    const old = body(null, { old: true });
    expect(old).toContain(OLD_BRIDGE.replace("'", "&#x27;"));
    expect(old).not.toContain("button");
  });
});
