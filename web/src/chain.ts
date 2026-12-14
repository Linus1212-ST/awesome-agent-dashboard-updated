// The pages of a step's Replies chain (StepChain.tsx), pure so the test reads it without the page.
import type { PlanResult, PlanStep, Run } from "./data";

type Ver = PlanStep["versions"][number];
export type ChainPage = { key: string; at: string; runId: string; result?: PlanResult; ver?: Ver; run?: Run; lastOfRun: boolean };

// a run on this step: a step run, a message sent on the step (Ask, Change, Quote), or an answer to a question on it
const onStep = (r: Run, stepId: string) => r.stepId === stepId || r.answerStep === stepId;

// every page of one step, oldest first (pure: chain.test.ts)
export function chainPages(stepId: string, sv: PlanStep | undefined, results: PlanResult[], runs: Run[], planId: string): ChainPage[] {
  const byId = new Map(results.map((r) => [r.id, r]));
  const pages: ChainPage[] = (sv?.versions ?? []).map((v, i) => {
    const result = v.resultId ? byId.get(v.resultId) : undefined;
    return { key: `v${v.n ?? i}`, at: v.at, runId: result?.runId ?? "", result, ver: v, lastOfRun: false };
  });
  const seen = new Set(pages.map((p) => p.runId).filter(Boolean));
  for (const r of runs) {
    if (r.planId !== planId || r.action !== "message" || seen.has(r.id) || !onStep(r, stepId)) continue;
    pages.push({ key: `r${r.id}`, at: r.createdAt, runId: r.id, run: r, lastOfRun: true });
    seen.add(r.id);
  }
  pages.sort((a, b) => (a.at ?? "").localeCompare(b.at ?? ""));
  // the last page of each run carries that run's card (report, Continue, Run again, Go back, fork, put)
  const last = new Map<string, number>();
  pages.forEach((p, i) => p.result && last.set(p.result.id, i));
  for (const i of last.values()) pages[i].lastOfRun = true;
  return pages;
}

// who asked, read from the run's own prompt
export const askedBy = (prompt: string) =>
  /^\(the session's own turn\)/.test(prompt) ? "the session's own turn" : /^The owner answered/.test(prompt) ? "you, on the review card" : "you";

