// A step's replies as one chain, paged like a session's Last reply (plan page C).
// The owner (2026-12-14, review 878565e9): "I think the result in the step need to store the chain of reply like the
// session has"; pick "Chain, replaces 3 views"; "the chain should stays like the current last reply in the session
// section which can move back and forth with default is the latest page, I will need to have a input to move to exact
// page too". One page is one reply: the step's own versions (each carries its result and run since 2026-11-30) and the
// runs on the step that post no step version (Ask, Change, an answer to a question on the step), oldest first.
// A run that posts on a step often carries no step id (a review answer, the session's own turn), so a page finds its run
// through the step version's result, never through the run's step id.
import { useEffect, useState } from "react";
import { Section } from "./Section";
import { Md } from "./Markdown";
import { Clamp } from "./Clamp";
import { PcText } from "./FileView";
import { dt } from "./fmt";
import { RunCard, nextSteps } from "./StepResults";
import { useCommand, usePlanPuts, type Plan, type PlanCopy, type PlanMove, type PlanResult, type PlanStep, type Run } from "./data";

import { askedBy, chainPages } from "./chain";

export function StepChain({ plan, stepId, steps, needs, sv, results, copies, moves, runs }: {
  plan: Plan; stepId: string; steps: { id: string; title: string }[]; needs: Record<string, string[] | null>; sv?: PlanStep;
  results: PlanResult[]; copies: PlanCopy[]; moves: PlanMove[]; runs: Run[];
}) {
  const pages = chainPages(stepId, sv, results, runs, plan.id);
  const total = pages.length;
  const [n, setN] = useState(total); // the latest page first
  const [typed, setTyped] = useState(String(total));
  // a new reply while the latest page is shown: stay on the latest
  const [was, setWas] = useState(total);
  useEffect(() => { if (total !== was) { if (n === was) setN(total); setWas(total); } }, [total]);
  const at = Math.min(Math.max(1, n), total);
  useEffect(() => setTyped(String(at)), [at]);
  const page = pages[at - 1];
  const cmd = useCommand(page?.runId ?? "") as (null | { prompt?: string; ownerText?: string; sessionId?: string; createdAt?: string });
  const puts = usePlanPuts(results.some((r) => r.stepId === stepId) ? plan.id : undefined);
  const back = moves.filter((m) => m.stepId === stepId);
  if (!total) return null;
  const go = (to: number) => setN(Math.min(Math.max(1, Math.round(to) || total), total));
  const prompt = page.run?.ownerText ?? page.run?.prompt ?? cmd?.ownerText ?? cmd?.prompt ?? "";
  const session = page.result?.sessionId ?? page.run?.sessionId ?? cmd?.sessionId ?? "";
  const state = page.ver?.state ?? page.run?.status ?? "";
  const text = page.ver?.reply ?? "";
  return (
    <Section id={`plan.chain.${plan.id}.${stepId}`} main title="Replies" extra={`${total} ${total === 1 ? "reply" : "replies"} · latest first`}>
      <p className="small muted pager" data-chain={stepId} data-page={at} data-pages={total}>
        <span className="pgset">
          <button className="pgbtn" disabled={at <= 1} onClick={() => go(at - 1)} aria-label="earlier reply">‹</button>{" "}
          reply{" "}
          <input className="pgin" type="number" min={1} max={total} value={typed} aria-label="go to reply"
            onChange={(e) => setTyped(e.target.value)} onBlur={() => go(Number(typed))}
            onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), go(Number(typed)))} />{" "}
          of {total}{" "}
          <button className="pgbtn" disabled={at >= total} onClick={() => go(at + 1)} aria-label="later reply">›</button>
        </span>{" "}
        <span>{page.at ? dt(page.at) : ""}{text ? ` · ${text.length.toLocaleString()} chars` : ""}</span>
      </p>
      <p className="small muted" data-chain-run={page.runId || "none"}>
        {page.runId ? <>run <a href={`/?run=${page.runId}`}>{page.runId.slice(0, 8)}</a></> : "before the link (2026-11-30): no run kept"}
        {session ? ` · session ${session.slice(0, 8)}` : ""}
        {state ? <> · <span className={"step-state " + state}>{state}</span></> : null}
        {page.ver?.by ? ` · by ${page.ver.by === "check" ? "the check" : page.ver.by}` : ""}
        {page.run?.kind ? ` · ${page.run.kind}` : ""}
      </p>
      {page.runId && (
        <div className="small muted asked">asked by {askedBy(prompt)}: <Clamp lines={4}><Md text={prompt || (cmd ? "(no prompt kept)" : "reading")} cwd={plan.cwd} /></Clamp></div>
      )}
      {page.ver ? <Md text={text} cwd={plan.cwd} />
        : page.run && (page.run.status === "done" || page.run.status === "lost") ? <PcText run={page.run.id} cwd={plan.cwd} />
        : page.run?.error ? <p className="bad small">{page.run.error}</p> : <p className="small muted">{page.run?.status ?? ""}</p>}
      {page.lastOfRun && page.result && (
        <RunCard plan={plan} r={page.result} shown={sv?.resultId === page.result.id} byOwner={sv?.chosenBy === "owner"}
          next={nextSteps(steps, needs, stepId)} all={results} copy={copies.find((c) => c.id === page.result!.id)} puts={puts} />
      )}
      {page.runId && page.ver && (
        <Section id={`plan.chain.full.${page.runId}`} title="Full reply of the run, from the PC" open={false}>
          <PcText run={page.runId} cwd={plan.cwd} />
        </Section>
      )}
      {back.length > 0 && (
        <Section id={`plan.moves.${plan.id}.${stepId}`} title="Your moves on this step" extra={back.length} open={false}>
          <ul className="small">
            {back.map((m) => (
              <li key={m.id} data-move={m.kind}>
                {dt(m.at)} · {m.kind === "back" ? "went back to" : m.kind === "again" ? "ran again from the start of" : "continued from"} run {m.run}
                {m.kind === "continue" && m.next ? `, to ${m.next}` : ""}
                {m.cleared.length ? ` · waiting for a run from here: ${m.cleared.join(", ")}; their runs are kept` : ""}
              </li>
            ))}
          </ul>
        </Section>
      )}
    </Section>
  );
}
