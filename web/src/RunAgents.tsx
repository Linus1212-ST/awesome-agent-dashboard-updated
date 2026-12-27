// The agents a run started: its subagents (the Agent tool) and the Report leader's reporters (project_report), each
// with what it was sent to do, its state now and its report (the owner, 2026-12-27: "the current run view is not get
// the sub agent and its result so need improve in this case.", "I doubt leader in office view won't have it too"; his
// pick on the preview: "A. All 4 parts"). The bridge reads them from the run's record on the PC (subagents.py); a
// background subagent that ended after the run is read from its own log. Asked when shown, again while one works;
// shown, never stored. No agent: nothing is drawn.
import { useEffect, useState } from "react";
import { bridgePostAny } from "./bridge";
import { Md } from "./Markdown";
import { Clamp } from "./Clamp";
import { Section } from "./Section";
import { nf } from "./fmt";

export type PcAgent = {
  id: string; kind: "agent" | "reporter"; desc: string; type: string; background: boolean; prompt: string;
  tools: Record<string, number>; calls: number; state: string; report: string; now: string;
  tokens: number | null; ms: number | null; later: boolean; run?: string;
};
export type PcLiveAgent = { desc: string; type: string; calls: number; state: string; now: string };
export const AGENTS_EVERY_MS = 5000;
export const pcAgents = (run: string) => bridgePostAny<{ agents: PcAgent[] }>("/text", { agents: run }).then((r) => r.answer);

const WORD: Record<string, string> = { done: "done", failed: "failed", stopped: "stopped", killed: "stopped", ended: "ended" };
export const agentWord = (s: string) => WORD[s] ?? "at work";
const cls = (s: string) => (s === "done" ? "ag-st done" : s === "at work" ? "ag-st work" : "ag-st bad");
const mins = (ms: number) => (ms < 60000 ? `${Math.max(1, Math.round(ms / 1000))} s` : `${(ms / 60000).toFixed(1)} min`);
const toolLine = (t: Record<string, number>) => Object.entries(t).sort((a, b) => b[1] - a[1]).map(([k, n]) => (n > 1 ? `${k} ×${n}` : k)).join(", ");

/** A count by state, for a head: "3 done · 1 at work". */
export const agentCounts = (rows: { state: string }[]) => {
  const c: Record<string, number> = {};
  rows.forEach((a) => (c[agentWord(a.state)] = (c[agentWord(a.state)] ?? 0) + 1));
  return ["done", "at work", "failed", "stopped", "ended"].filter((k) => c[k]).map((k) => `${c[k]} ${k}`).join(" · ");
};

function AgentRow({ a, cwd }: { a: PcAgent; cwd: string }) {
  const word = agentWord(a.state);
  const meta = [a.kind === "reporter" ? "read-only reporter" : a.type, a.kind === "reporter" ? "" : a.background ? "background" : "waited for",
    a.calls ? `${a.calls} tool ${a.calls === 1 ? "call" : "calls"}` : "", a.tokens ? `${nf(a.tokens)} tok` : "", a.ms ? mins(a.ms) : ""].filter(Boolean);
  return (
    <details className="ag-row" data-agent={a.id} data-state={word}>
      <summary>
        <span className={cls(word)}>{word}</span><b>{a.desc}</b>
        <span className="small muted"> · {meta.join(" · ")}{word === "at work" && a.now ? ` · now: ${a.now}` : ""}</span>
      </summary>
      <div className="ag-body">
        {a.later && <p className="small muted">Ended after this run; its end and report are read from its own log.</p>}
        {a.run && <p className="small muted">Reporter run {a.run.slice(0, 8)}</p>}
        {a.prompt && <div className="small"><b>Sent to do</b> <span className="muted">({nf(a.prompt.length)} chars)</span><Clamp lines={4}>{a.prompt}</Clamp></div>}
        {a.calls > 0 && <p className="small"><b>Tools</b> {toolLine(a.tools)}</p>}
        <div className="ag-rep">
          <p className="small"><b>Report</b></p>
          {a.report ? <Md text={a.report} cwd={cwd} /> : <p className="small muted">{word === "at work" ? "It works: the report comes when it ends." : "No report."}</p>}
        </div>
      </div>
    </details>
  );
}

/** The run's agents as a section: "Subagents" in the run view, "Agents it sent" under the leader's ask. */
export function RunAgents({ run, cwd, live, id = "run.agents", title = "Subagents" }: { run: string; cwd: string; live: boolean; id?: string; title?: string }) {
  const [got, setGot] = useState<PcAgent[] | string | null>(null);
  const working = Array.isArray(got) && got.some((a) => agentWord(a.state) === "at work");
  useEffect(() => {
    let on = true;
    const ask = () => pcAgents(run).then((r) => on && setGot(Array.isArray(r?.agents) ? r.agents : []), (e) => on && setGot(String(e.message ?? e)));
    ask();
    // while the run goes, or one of its background agents still works after it: asked again
    const i = live || working ? setInterval(ask, AGENTS_EVERY_MS) : undefined;
    return () => ((on = false), clearInterval(i));
  }, [run, live, working]);
  // a bridge started before this was built answers "ask for a session or a run": it lists them after a restart
  if (typeof got === "string") return /ask for a session/.test(got) ? <p className="muted small" data-run-agents="old-bridge">{title}: the bridge lists them after its next restart.</p> : null;
  if (!got || got.length === 0) return null;
  return (
    <Section id={id} title={title} extra={`${got.length} · ${agentCounts(got)}`}>
      <div className="ag-list" data-run-agents={got.length}>
        {got.map((a) => <AgentRow key={a.id} a={a} cwd={cwd} />)}
      </div>
    </Section>
  );
}

/** One line per agent under the Live text: "- agent: <name> (<type>) · 4 tools · done". */
export function LiveAgents({ rows }: { rows?: PcLiveAgent[] }) {
  if (!Array.isArray(rows) || rows.length === 0) return null;
  return (
    <div className="ag-live" data-live-agents={rows.length}>
      {rows.map((a, i) => {
        const word = agentWord(a.state);
        return (
          <p key={i} className="small">
            - agent: <b>{a.desc}</b> ({a.type}) · {a.calls} tool{a.calls === 1 ? "" : "s"} · <span className={cls(word)}>{word}</span>
            {word === "at work" && a.now && a.now !== a.desc ? <span className="muted"> · now: {a.now}</span> : null}
          </p>
        );
      })}
    </div>
  );
}
