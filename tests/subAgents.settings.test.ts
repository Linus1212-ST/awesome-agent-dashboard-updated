import { describe, expect, it } from "vitest";
import { SUB_RULE, subAgentsOf } from "../web/src/data";

// the owner, 2026-12-30: "I can config the numbers with the runs and models like I type in prompt previously so next
// time I can change manually" (Settings, Runs, group Sub agents; bridge agentcap.py limits_of reads the same value)
describe("sub agent numbers and models", () => {
  it("nothing saved: the rule as the owner typed it, 3 on Opus and 1 on Fable", () => {
    expect(subAgentsOf(undefined)).toEqual(SUB_RULE);
    expect(SUB_RULE).toEqual({ hand: { max: 3, model: "opus" }, think: { max: 1, model: "fable" } });
  });
  it("a saved value is kept; a missing part keeps the rule", () => {
    expect(subAgentsOf({ hand: { max: 5, model: "sonnet" } })).toEqual({ hand: { max: 5, model: "sonnet" }, think: SUB_RULE.think });
    expect(subAgentsOf({ think: { max: 0, model: "opus" } }).think).toEqual({ max: 0, model: "opus" });
  });
  it("a broken value falls back to the rule, as the hook does", () => {
    expect(subAgentsOf({ hand: { max: 99, model: "gpt" }, think: { max: 1.5, model: "" } })).toEqual(SUB_RULE);
    expect(subAgentsOf("x")).toEqual(SUB_RULE);
  });
});
