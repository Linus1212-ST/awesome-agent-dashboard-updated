// The agents a run started: its subagents (the Agent tool) and the Report leader's reporters (project_report), each
// with what it was sent to do, its state now and its report (the owner, 2026-12-27: "the current run view is not get
// the sub agent and its result so need improve in this case.", "I doubt leader in office view won't have it too"; his
// pick on the preview: "A. All 4 parts"). The bridge reads them from the run's record on the PC (subagents.py); a
// background subagent that ended after the run is read from its own log. Asked when shown, again while one works;
// shown, never stored. No agent: nothing is drawn.
//
// The board (the owner, 2026-12-27: "the current multiple agents running task report is hard to track, do some
// suggestions and preview to optimize and simplicity to control the progress", "I still don't see the subagent
// section"; on the preview of the five parts, 2026-12-28: "yes I want it so do and push"):
// 1. a mark on the run's row (RunMark): the agent count and a state bar, seen without opening the run;
// 2. the board is the first part of the open run, above the Prompt;
// 3. one line per agent: state, name, what it does now, tool calls, time; failed and at work come first;
// 4. a tap shows the first lines of the report; the full report and the order it got are folds;
// 5. Stop and Message on each agent at work, Stop all on the board. A subagent lives inside its session, so Stop and
//    Message go to that session as a message (it stops the agent with TaskStop, or passes the text on with
//    SendMessage, when it takes the message); a reporter is a run of its own and is stopped as a run.
import { useEffect, useState } from "react";
import { bridgePostAny } from "./bridge";
import { sendMessage, stopRun, useAgentsAtWork, type Run } from "./data";
import { Md } from "./Markdown";
import { Section } from "./Section";
import { nf } from "./fmt";

export type PcAgent = {
  id: string; kind: "agent" | "reporter"; desc: string; type: string; background: boolean; prompt: string;
  tools: Record<string, number>; calls: number; state: string; report: string; now: string;
  tokens: number | null; ms: number | null; later: boolean; run?: string; why?: string;
};
export type PcLiveAgent = { desc: string; type: string; calls: number; state: string; now: string };
export type AgentMark = { n: number; done: number; work: number; bad: number };
/** Where a Stop or a Message of the board goes: the run's box and its session. */
export type AgentOwner = { machine: string; sessionId?: string; cwd: string };
export const AGENTS_EVERY_MS = 5000;
export const MARKS_EVERY_MS = 15000;
export const RESULT_LINES = 3;
export const pcAgents = (run: string) => bridgePostAny<{ agents: PcAgent[] }>("/text", { agents: run }).then((r) => r.answer);
export const pcAgentMarks = (runs: string[]) =>
  bridgePostAny<{ marks?: Record<string, AgentMark> }>("/text", { agentMarks: runs }).then((r) => r.answer?.marks ?? {});

const WORD: Record<string, string> = { done: "done", failed: "failed", stopped: "stopped", killed: "stopped", ended: "ended" };
export const agentWord = (s: string) => WORD[s] ?? "at work";
const cls = (s: string) => (s === "done" ? "ag-st done" : s === "at work" ? "ag-st work" : "ag-st bad");
const seg = (s: string) => (agentWord(s) === "done" ? "done" : agentWord(s) === "at work" ? "work" : "bad");
const mins = (ms: number) => (ms < 60000 ? `${Math.max(1, Math.round(ms / 1000))} s` : `${(ms / 60000).toFixed(1)} min`);
const toolLine = (t: Record<string, number>) => Object.entries(t).sort((a, b) => b[1] - a[1]).map(([k, n]) => (n > 1 ? `${k} ×${n}` : k)).join(", ");
// failed and stopped first (they need a look), then at work, then done; the start order inside each
const RANK: Record<string, number> = { "at work": 1, done: 2 };
export const boardOrder = <T extends { state: string }>(rows: T[]): T[] =>
  rows.map((a, i) => ({ a, i })).sort((x, y) => (RANK[agentWord(x.a.state)] ?? 0) - (RANK[agentWord(y.a.state)] ?? 0) || x.i - y.i).map((x) => x.a);
export const markOf = (rows: { state: string }[]): AgentMark => {
  const m = { n: rows.length, done: 0, work: 0, bad: 0 };
  rows.forEach((a) => (m[seg(a.state) as "done" | "work" | "bad"] += 1));
  return m;
};
/** The first lines of a report that hold text: the result at a glance. */
export const firstLines = (report: string, n = RESULT_LINES) => (report ?? "").split("\n").filter((l) => l.trim()).slice(0, n).join("\n");

/** A count by state, for a head: "3 done · 1 at work". */
export const agentCounts = (rows: { state: string }[]) => {
  const c: Record<string, number> = {};
  rows.forEach((a) => (c[agentWord(a.state)] = (c[agentWord(a.state)] ?? 0) + 1));
  return ["failed", "stopped", "ended", "at work", "done"].filter((k) => c[k]).map((k) => `${c[k]} ${k}`).join(" · ");
};

/** One block per agent, coloured by state: failed, at work, done. */
function Bar({ m }: { m: AgentMark }) {
  const kinds = [...Array(m.bad).fill("bad"), ...Array(m.work).fill("work"), ...Array(m.done).fill("done")] as string[];
  return <span className="ag-bar" role="img" aria-label={`${m.n} agents: ${m.bad} failed, ${m.work} at work, ${m.done} done`}>{kinds.map((k, i) => <i key={i} className={k} />)}</span>;
}
const Counts = ({ m }: { m: AgentMark }) => (
  <>
    {m.bad > 0 && <> · <span className="ag-c bad">{m.bad} failed</span></>}
    {m.work > 0 && <> · <span className="ag-c work">{m.work} at work</span></>}
    {m.done > 0 && <> · <span className="ag-c done">{m.done} done</span></>}
  </>
);

/** The marks of the listed runs' rows, in one read; again while a run goes or an agent is at work. A bridge started
 *  before this was built answers an error: no mark is drawn until its restart. */
export function useAgentMarks(ids: string[], live: boolean): Record<string, AgentMark> {
  const [marks, setMarks] = useState<Record<string, AgentMark>>({});
  const key = ids.join(",");
  const working = Object.values(marks).some((m) => m.work > 0);
  useEffect(() => {
    if (!key) return;
    let on = true;
    const ask = () => pcAgentMarks(key.split(",")).then((m) => on && setMarks(m), () => undefined);
    ask();
    const i = live || working ? setInterval(ask, MARKS_EVERY_MS) : undefined;
    return () => ((on = false), clearInterval(i));
  }, [key, live, working]);
  return marks;
}

/** The mark on a run's row: "8 agents · 1 at work · 7 done" and the state bar. */
export function RunMark({ m }: { m?: AgentMark }) {
  if (!m || !m.n) return null;
  return (
    <span className="ag-mark" data-run-mark={m.n} data-work={m.work} data-bad={m.bad}>
      <b>{m.n} {m.n === 1 ? "agent" : "agents"}</b><Counts m={m} /><Bar m={m} />
    </span>
  );
}

const stopText = (a: PcAgent) =>
  `The owner pressed Stop on your subagent "${a.desc}" (its Agent call id ${a.id}). Stop it now with TaskStop and do not start it again. Then say in one line what it had done.`;
const passText = (a: PcAgent, text: string) =>
  `The owner sends this message to your subagent "${a.desc}" (its Agent call id ${a.id}). Pass it on with SendMessage, word for word, then go on with your work.\n\n${text}`;
const DRAFT = "aad.agent.msg.";

function AgentRow({ a, cwd, owner }: { a: PcAgent; cwd: string; owner?: AgentOwner }) {
  const word = agentWord(a.state);
  const meta = [a.kind === "reporter" ? "read-only reporter" : a.type, a.kind === "reporter" ? "" : a.background ? "background" : "waited for",
    a.calls ? `${a.calls} tool ${a.calls === 1 ? "call" : "calls"}` : "", a.tokens ? `${nf(a.tokens)} tok` : "", a.ms ? mins(a.ms) : ""].filter(Boolean);
  const first = firstLines(a.report);
  const [note, setNote] = useState("");
  const [box, setBox] = useState(false);
  const [text, setText] = useState(() => { try { return localStorage.getItem(DRAFT + a.id) ?? ""; } catch { return ""; } });
  const draft = (v: string) => { setText(v); try { if (v) localStorage.setItem(DRAFT + a.id, v); else localStorage.removeItem(DRAFT + a.id); } catch { /* a full store keeps the text on screen only */ } };
  // a reporter is its own run: stopped as a run. A subagent is stopped and written to through its session.
  const canStop = word === "at work" && !!owner && (a.kind === "reporter" ? !!a.run : !!owner.sessionId);
  const canWrite = word === "at work" && !!owner?.sessionId && a.kind === "agent";
  const fail = (e: unknown) => setNote("Not sent: " + String((e as Error)?.message ?? e));
  const stop = () => {
    if (!owner) return;
    setNote("Sending the stop.");
    (a.kind === "reporter" ? stopRun(owner.machine, a.run!) : sendMessage(owner.machine, owner.sessionId!, owner.cwd, stopText(a)))
      .then(() => setNote(a.kind === "reporter" ? "Stop sent to the reporter's run." : "Stop sent to the session: it stops this agent when it takes the message."), fail);
  };
  const send = () => {
    if (!owner?.sessionId || !text.trim()) return;
    setNote("Sending the message.");
    sendMessage(owner.machine, owner.sessionId, owner.cwd, passText(a, text.trim()))
      .then(() => { draft(""); setBox(false); setNote("Message sent to the session: it passes it on when it takes the message."); }, fail);
  };
  return (
    <details className="ag-row" data-agent={a.id} data-state={word}>
      <summary>
        <span className={cls(word)}>{word}</span>
        <span className="ag-name"><b>{a.desc}</b>{word === "at work" && a.now && a.now !== a.desc ? <span className="small muted ag-now">now: {a.now}</span> : null}</span>
        <span className="small muted ag-meta">{meta.join(" · ")}</span>
      </summary>
      <div className="ag-body">
        {a.why ? <p className="small" data-agent-why>Stopped: {a.why}, so it no longer works.</p>
          : a.later && <p className="small muted">Ended after this run; its end and report are read from its own log.</p>}
        <div className={"ag-rep" + (first ? "" : " none")} data-result>
          <p className="small"><b>Result</b></p>
          {first ? <Md text={first} cwd={cwd} /> : <p className="small muted">{word === "at work" ? "At work: the report comes when it ends." : "No report."}</p>}
        </div>
        {(canStop || canWrite) && (
          <div className="actions ag-acts">
            {canStop && <button className="ag-stop" data-act="agent-stop" onClick={stop}>Stop</button>}
            {canWrite && <button data-act="agent-message" aria-expanded={box} onClick={() => setBox(!box)}>Message</button>}
          </div>
        )}
        {box && canWrite && (
          <div className="ag-msg">
            <textarea rows={3} value={text} placeholder={`A message to "${a.desc}"`} onChange={(e) => draft(e.target.value)} />
            <div className="actions"><button data-act="agent-send" disabled={!text.trim()} onClick={send}>Send</button></div>
          </div>
        )}
        {note && <p className="small ag-note" data-agent-note>{note}</p>}
        {a.report && a.report.trim() !== first.trim() && (
          <details className="ag-sub" data-full-report>
            <summary className="small">Full report <span className="muted">{nf(a.report.length)} chars</span></summary>
            <Md text={a.report} cwd={cwd} />
          </details>
        )}
        {a.prompt && (
          <details className="ag-sub" data-order>
            <summary className="small">Order it got <span className="muted">{nf(a.prompt.length)} chars</span></summary>
            <Md text={a.prompt} cwd={cwd} />
          </details>
        )}
        {a.calls > 0 && <p className="small"><b>Tools</b> {toolLine(a.tools)}</p>}
        {a.run && <p className="small muted">Reporter run {a.run.slice(0, 8)}</p>}
      </div>
    </details>
  );
}

/** The run's agents as a board: "Agents" in the run view, "Agents it sent" under the leader's ask. */
export function RunAgents({ run, cwd, live, id = "run.board", title = "Agents", owner }: { run: string; cwd: string; live: boolean; id?: string; title?: string; owner?: AgentOwner }) {
  const [got, setGot] = useState<PcAgent[] | string | null>(null);
  const [note, setNote] = useState("");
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
  const rows = boardOrder(got);
  const m = markOf(got);
  const atWork = got.filter((a) => agentWord(a.state) === "at work");
  const subs = atWork.filter((a) => a.kind === "agent");
  const reps = atWork.filter((a) => a.kind === "reporter" && a.run);
  const canAll = !!owner && atWork.length > 0 && (reps.length > 0 || (subs.length > 0 && !!owner.sessionId));
  const stopAll = () => {
    if (!owner) return;
    setNote("Sending the stops.");
    const jobs: Promise<unknown>[] = reps.map((a) => stopRun(owner.machine, a.run!));
    if (subs.length && owner.sessionId)
      jobs.push(sendMessage(owner.machine, owner.sessionId, owner.cwd,
        `The owner pressed Stop all on your subagents. Stop each of these now with TaskStop and do not start them again:\n${subs.map((a) => `- "${a.desc}" (its Agent call id ${a.id})`).join("\n")}\nThen say in one line each what it had done.`));
    Promise.all(jobs).then(() => setNote(`Stop sent for ${atWork.length} at work: the session stops its agents when it takes the message.`), (e) => setNote("Not sent: " + String(e?.message ?? e)));
  };
  return (
    <Section id={id} title={title} extra={`${m.done} of ${m.n} done`}>
      <div className="ag-list" data-run-agents={got.length}>
        <div className="ag-head">
          <Bar m={m} />
          <p className="small ag-legend">
            <span className="ag-c bad">failed {m.bad}</span> <span className="ag-c work">at work {m.work}</span> <span className="ag-c done">done {m.done}</span>
            <span className="muted"> · one block is one agent, {m.n} in all</span>
          </p>
          {canAll && <div className="actions ag-acts"><button className="ag-stop" data-act="agent-stop-all" onClick={stopAll}>Stop all at work ({atWork.length})</button></div>}
          {note && <p className="small ag-note" data-agent-note>{note}</p>}
        </div>
        {rows.map((a) => <AgentRow key={a.id} a={a} cwd={cwd} owner={owner} />)}
      </div>
    </Section>
  );
}

/** The agents still at work from the other runs of a session (the owner, 2026-12-30: "on dashboard I don't see the
 *  sub-agents working, thread or inside the main run"; his pick "A. All 3 fixes", fix 2 "the thread and its newest run
 *  show the live agents of every run of the session"). One board per run whose turn ended while its agents work
 *  (agentsAtWork, bridge agentswork.py); nothing is drawn when none works. */
export function ThreadAgents({ sessionId, except, cwd, id = "thread.agents" }: { sessionId?: string; except?: string; cwd: string; id?: string }) {
  const atWork = useAgentsAtWork();
  if (!sessionId) return null;
  const runs = atWork.filter((r) => r.sessionId === sessionId && r.id !== except);
  if (!runs.length) return null;
  const n = runs.reduce((k, r) => k + (r.agentsAtWork ?? 0), 0);
  const what = (r: Run) => (r.ownerText || r.prompt || "").split("\n")[0].slice(0, 70);
  return (
    <Section id={id} title={except ? "Agents at work from earlier runs of this thread" : "Agents at work in this thread"} extra={`${n} at work`}>
      <div data-thread-agents={n}>
        {runs.map((r) => (
          <RunAgents key={r.id} run={r.id} cwd={r.cwd ?? r.folder ?? cwd} live id={`${id}.${r.id}`}
            title={`Run ${r.id.slice(0, 8)}${what(r) ? ` · ${what(r)}` : ""}`} owner={{ machine: r.machine, sessionId: r.sessionId, cwd: r.cwd ?? r.folder ?? cwd }} />
        ))}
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
