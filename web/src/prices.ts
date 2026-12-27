// List prices in USD per million tokens, to split a day's list-price estimate by token kind (the owner, 2026-12-28:
// "the current token kind dashboard is wrong where everything is cache read token kind, fix it and push").
// A copy of bridge/agent_bridge/prices.py, which stays the truth: tests/prices.test.ts fails when the two differ.
import type { Tokens } from "./data";

export const KIND_KEYS = ["input", "output", "cacheWrite5m", "cacheWrite1h", "cacheRead"] as const;
export type Kind = (typeof KIND_KEYS)[number];

// model: [input, output, cache write 5m, cache write 1h, cache read]
export const PRICES: Record<string, [number, number, number, number, number]> = {
  "claude-fable-5-2": [8.0, 40.0, 10.0, 16.0, 0.2],
  "claude-fable-5-1": [10.0, 50.0, 12.5, 20.0, 0.25],
  "claude-fable-5": [10.0, 50.0, 12.5, 20.0, 1.0],
  "claude-opus-5-5": [4.0, 20.0, 5.0, 8.0, 0.2],
  "claude-opus-5": [5.0, 25.0, 6.25, 10.0, 0.5],
  "claude-opus-4-8": [5.0, 25.0, 6.25, 10.0, 0.5],
  "claude-opus-4-7": [5.0, 25.0, 6.25, 10.0, 0.5],
  "claude-opus-4-6": [5.0, 25.0, 6.25, 10.0, 0.5],
  "claude-sonnet-5-5": [2.0, 10.0, 2.5, 4.0, 0.2],
  "claude-sonnet-5": [2.0, 10.0, 2.5, 4.0, 0.2],
  "claude-sonnet-4-6": [3.0, 15.0, 3.75, 6.0, 0.3],
  "claude-haiku-5-5": [0.1, 0.5, 0.125, 0.2, 0.01],
  "claude-haiku-4-5": [1.0, 5.0, 1.25, 2.0, 0.1],
};

// A day's list-price dollars per token kind, from its tokens per model. A model with no listed price adds no dollars
// (the bridge counts its tokens as unpricedTokens the same way), so the five parts add up to the day's costUsd.
export function kindCost(byModel: Record<string, Partial<Tokens>> | undefined): Record<Kind, number> {
  const out: Record<Kind, number> = { input: 0, output: 0, cacheWrite5m: 0, cacheWrite1h: 0, cacheRead: 0 };
  for (const [model, t] of Object.entries(byModel ?? {})) {
    const p = PRICES[model];
    if (!p || !t) continue;
    KIND_KEYS.forEach((k, i) => { out[k] += ((t[k] as number) || 0) * p[i] / 1_000_000; });
  }
  return out;
}
