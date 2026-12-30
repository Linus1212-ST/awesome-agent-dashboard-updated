import { describe, expect, it } from "vitest";
import { SUB_RULE, helperList, subAgentsOf } from "../web/src/data";

// the owner, 2026-12-30: "I can config the numbers with the runs and models like I type in prompt previously so next
// time I can change manually" (Settings, Runs, group Sub agents; bridge agentcap.py limits_of reads the same value)
describe("sub agent numbers and models", () => {
  it("nothing saved: the rule as the owner typed it, 3 on Opus and 1 on Fable", () => {
    expect(subAgentsOf(undefined)).toEqual(SUB_RULE);
    expect(SUB_RULE).toEqual({ hand: { max: 3, model: "opus" }, think: { max: 1, model: "fable" }, main: ["fable", "opus"], helpers: ["Explore", "web-fetch"] });
  });
  it("a saved value is kept; a missing part keeps the rule", () => {
    expect(subAgentsOf({ hand: { max: 5, model: "sonnet" } })).toEqual({ ...SUB_RULE, hand: { max: 5, model: "sonnet" } });
    expect(subAgentsOf({ think: { max: 0, model: "opus" } }).think).toEqual({ max: 0, model: "opus" });
  });
  it("a broken value falls back to the rule, as the hook does", () => {
    expect(subAgentsOf({ hand: { max: 99, model: "gpt" }, think: { max: 1.5, model: "" } })).toEqual(SUB_RULE);
    expect(subAgentsOf("x")).toEqual(SUB_RULE);
  });
  // the owner, 2026-12-30: "build and push both" (the fields Main agent and Get-data helpers)
  it("main agent models: the saved picks; none or unknown ones keep Fable and Opus", () => {
    expect(subAgentsOf({ main: ["sonnet", "opus"] }).main).toEqual(["opus", "sonnet"]);
    expect(subAgentsOf({ main: ["opus", "fable"] }).main).toEqual(["fable", "opus"]);
    expect(subAgentsOf({ main: [] }).main).toEqual(["fable", "opus"]);
    expect(subAgentsOf({ main: ["gpt"] }).main).toEqual(["fable", "opus"]);
  });
  it("helper types: the saved names; an empty list means no helper; a bad name is left out", () => {
    expect(subAgentsOf({ helpers: ["Plan", "web-fetch"] }).helpers).toEqual(["Plan", "web-fetch"]);
    expect(subAgentsOf({ helpers: [] }).helpers).toEqual([]);
    expect(helperList("Explore, web-fetch  Plan bad!name Explore")).toEqual({ ok: ["Explore", "web-fetch", "Plan"], bad: ["bad!name"] });
  });
});
