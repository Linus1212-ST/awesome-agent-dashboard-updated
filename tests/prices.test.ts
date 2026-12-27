// The page's price table is a copy of the bridge's (bridge/agent_bridge/prices.py, the truth): this fails when they differ.
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { KIND_KEYS, PRICES, kindCost } from "../web/src/prices";

const bridgePrices = (): Record<string, number[]> => {
  const src = readFileSync(new URL("../bridge/agent_bridge/prices.py", import.meta.url), "utf8");
  const out: Record<string, number[]> = {};
  for (const m of src.matchAll(/^\s*"([^"]+)":\s*\(([^)]+)\),/gm)) out[m[1]] = m[2].split(",").map((x) => Number(x.trim()));
  return out;
};

describe("token kind prices", () => {
  it("the page's table equals the bridge's, model by model", () => {
    const bridge = bridgePrices();
    expect(Object.keys(bridge).length).toBeGreaterThan(5); // the reader really read the table
    expect(Object.keys(PRICES).sort()).toEqual(Object.keys(bridge).sort());
    for (const [model, p] of Object.entries(bridge)) expect(PRICES[model]).toEqual(p);
  });

  it("a day's five kinds add up to its cost, and a cache read is priced far under its count", () => {
    const day = {
      "claude-fable-5-2": { input: 164, output: 86_533, cacheWrite5m: 0, cacheWrite1h: 934_687, cacheRead: 12_132_077 },
    };
    const c = kindCost(day);
    expect(c.cacheWrite1h).toBeCloseTo(14.954992, 6);
    expect(c.cacheRead).toBeCloseTo(2.426415, 6);
    expect(c.output).toBeCloseTo(3.46132, 6);
    expect(KIND_KEYS.reduce((a, k) => a + c[k], 0)).toBeCloseTo(20.844039, 5);
    expect(c.cacheRead).toBeLessThan(c.cacheWrite1h); // 92% of the tokens, 12% of the dollars
  });

  it("a model with no price, a missing field and a missing day add no dollars", () => {
    expect(kindCost({ "some-new-model": { input: 1_000_000 } }).input).toBe(0);
    expect(kindCost({ "claude-opus-5-5": { output: 1_000_000 } })).toEqual({ input: 0, output: 20, cacheWrite5m: 0, cacheWrite1h: 0, cacheRead: 0 });
    expect(kindCost(undefined).cacheRead).toBe(0);
  });
});
