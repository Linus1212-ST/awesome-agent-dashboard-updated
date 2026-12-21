// Personal Home and a task's thread (plan 320158045dcd43998eaf s5). The owner, 2026-12-14 (dec:735): "so how the session
// control of personal work? and how a person can relate what his/her context link with what session? how to continue
// the work?"; picks "I like option a" = Home card + thread (dec:737), "one list, needs-you first" (dec:738), "No tiles,
// task list only" (dec:739). The list and its order live in personal.ts; the bridge marks the work (personal.py).
//
// Home: one count line and one list. A task that needs you shows its last reply (the question) with a continue box
// (Ctrl + Enter sends), Send and Open thread; a running task one line with its live last line; done tasks last.
// Thread: the context strip (folder, files read and written, the first ask, the session id), the whole talk, a continue
// box that resumes the SAME session, and Stop, Fork, Done, Move to Agent (clears the personal mark).
//
// OK, close (the owner, 2026-12-21: "the thread on personal tab need to close with ok when need me trigger, current I
// cannot close the need me thread"): a task that needs you closes with one press, on its Home card and in its thread.
// It marks the task done (bridge personal.py set_state) and sends nothing to the session: an "ok" typed in the box is a
// message, the session answers it and that new reply put the task back in "needs you".
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import "./personal.css";
import { sendMessage, setPersonal, stopRun, usePersonalMarks, usePersonalRuns, usePersonalSessions } from "./data";
import { bridgePostAny } from "./bridge";
import { LiveText, LIVE_EVERY_MS, pcLive, pcText } from "./FileView";
import { Md } from "./Markdown";
import { Clamp } from "./Clamp";
import { useKept } from "./kept";
import { onSendKey, sendKeyHint } from "./sendKey";
import { ago, tm } from "./fmt";
import { contextStrip, countLine, homeTasks, liveLine, type HomeTask, type Thread } from "./personal";

const STATE_WORDS = { needs: "waiting for you", running: "running", done: "done" } as const;
const since = (iso: string) => (iso ? ` · ${ago(iso)}` : "");

function useHomeTasks() {
  const marks = usePersonalMarks();
  const runs = usePersonalRuns();
  const sessions = usePersonalSessions();
  const tasks = useMemo(() => homeTasks(marks ?? [], sessions ?? [], runs ?? []), [marks, sessions, runs]);
  return { tasks, loading: marks === null || runs === null || sessions === null };
}

// The header's "need you" count in Personal: the Home tasks that wait for the owner, the same number Home shows (it read
// personal inbox items before, so Home said "1 needs you" while the header said "0 need you"). Draws nothing.
export function HomeNeeds({ onCount }: { onCount: (n: number) => void }) {
  const { tasks } = useHomeTasks();
  const n = tasks.filter((t) => t.state === "needs").length;
  useEffect(() => onCount(n), [n]);
  return null;
}

export function PersonalHome() {
  const { tasks, loading } = useHomeTasks();
  return <HomeView tasks={tasks} loading={loading} />;
}

// Q10 (the owner, 2026-12-15, on "Ctrl + Backspace on Home: list the tasks, Enter opens the thread": "build it"): the item
// popup of Home lists the tasks in the Home order (needs you first); a row opens that task's thread with the cursor in its
// continue box. The popup and Home talk through one window event, so Home keeps its own open thread.
export const OPEN_TASK = "aad.home.open";
export const openTask = (key: string) => window.dispatchEvent(new CustomEvent<string>(OPEN_TASK, { detail: key }));

export function HomeSide() {
  const { tasks, loading } = useHomeTasks();
  return (
    <ul className="list" data-home-side>
      {tasks.map((t) => (
        <li key={t.key} className="row" data-task={t.key} onClick={() => openTask(t.key)}>
          <div className="grow">
            <div className="title">{t.title}</div>
            <div className="muted small">{STATE_WORDS[t.state]}{since(t.at)}</div>
          </div>
        </li>
      ))}
      {!loading && tasks.length === 0 && <li className="row muted">No personal tasks yet.</li>}
      {loading && <li className="row muted">loading</li>}
    </ul>
  );
}

// The Home list and the thread, from the tasks given (PersonalHome reads them; a fixture page can give its own).
// threads: given talks by session id, read from the PC when not given.
export function HomeView({ tasks, loading, threads, opened = null }: { tasks: HomeTask[]; loading: boolean; threads?: Record<string, Thread>; opened?: string | null }) {
  const [open, setOpen] = useState<string | null>(opened); // the task whose thread is open
  const [expanded, setExpanded] = useState<string | null>(null);
  const [focusBox, setFocusBox] = useState(0); // bumped by the Ctrl + Backspace popup: the cursor goes into the continue box
  useEffect(() => {
    const on = (e: Event) => { setOpen((e as CustomEvent<string>).detail); setFocusBox((n) => n + 1); };
    window.addEventListener(OPEN_TASK, on);
    return () => window.removeEventListener(OPEN_TASK, on);
  }, []);
  const task = open ? tasks.find((t) => t.key === open) : undefined;
  if (task) return <ThreadView task={task} given={threads?.[task.sessionId]} onBack={() => setOpen(null)} focusBox={focusBox} />;
  const firstNeeds = tasks.find((t) => t.state === "needs")?.key;
  const shownOpen = expanded ?? firstNeeds;
  return (
    <div className="ph" data-personal-home>
      <div className="ph-head">
        <h1 className="ph-title">Home</h1>
        <span className="muted" data-mark="count">{loading ? "loading" : countLine(tasks)}</span>
      </div>
      {!loading && tasks.length === 0 && <p className="muted">No personal tasks yet. Start one with + New task at the top: a task started there is personal.</p>}
      <ul className="ph-list" data-mark="list">
        {tasks.map((t) => (
          <TaskCard key={t.key} t={t} open={t.state === "needs" && shownOpen === t.key} onExpand={() => setExpanded(t.key)} onThread={() => setOpen(t.key)} />
        ))}
      </ul>
    </div>
  );
}

// Q13 (the owner, 2026-12-15: "the task in Home page hasn't shown the result which need to add it"): the session record
// holds no reply text (the sync writes counts and prompts only), so the card asks the PC for the session's last reply, as
// Sessions > Last reply does (texts.py, never stored); read again when the task's newest run moves
function useLastReply(t: HomeTask): string {
  const [got, setGot] = useState("");
  const when = `${t.sessionId} ${t.last?.id ?? ""} ${t.last?.status ?? ""} ${t.session?.lastAt ?? ""}`;
  useEffect(() => {
    if (t.reply || t.state === "running" || (!t.sessionId && t.last?.action !== "local")) return;
    let on = true;
    // a session's last reply; a local-model run (Q11) has no session, its answer is the run's own text
    pcText(t.sessionId ? { session: t.sessionId } : { run: t.last!.id }).then((r) => on && setGot(r.text ?? ""), () => undefined);
    return () => { on = false; };
  }, [when, t.reply, t.state]);
  return t.reply || got;
}

function TaskCard({ t: given, open, onExpand, onThread }: { t: HomeTask; open: boolean; onExpand: () => void; onThread: () => void }) {
  const reply = useLastReply(given);
  const t = { ...given, reply };
  const mark = t.state === "needs" ? <span className="chip ph-needs">needs you</span> : t.state === "running" ? <span className="dot live" aria-label="running" /> : <span aria-label="done">✓</span>;
  return (
    <li className={`ph-card ph-${t.state}`} data-state={t.state} data-task={t.key}>
      <div className="ph-line">
        {mark}{" "}
        <button className="ph-name" onClick={t.state === "needs" && !open ? onExpand : onThread} title={t.state === "needs" && !open ? "Show the question and the continue box" : "Open the thread"}>
          {t.title}
        </button>
        <span className="muted"> · {STATE_WORDS[t.state]}{since(t.at)}</span>
      </div>
      {t.state === "running" && <RunningLine t={t} />}
      {t.state === "needs" && t.reply && (open ? <div className="ph-reply"><Clamp lines={6}><Md text={t.reply} cwd={t.cwd} /></Clamp></div>
        : <p className="muted ph-one">{oneLine(t.reply)}</p>)}
      {t.state === "done" && t.reply && <p className="muted ph-one" data-mark="result">{oneLine(t.reply)}</p>}
      {t.state === "needs" && open && <ContinueBox t={t} onThread={onThread}>{() => <OkClose t={t} />}</ContinueBox>}
    </li>
  );
}

const oneLine = (s: string) => {
  const l = s.trim().split("\n").filter((x) => x.trim()).at(-1)?.trim() ?? "";
  return l.length > 160 ? l.slice(0, 159) + "…" : l;
};

// The running task's live last line: its headline, else the last line the PC streamed (asked every 2 s, never stored)
function RunningLine({ t }: { t: HomeTask }) {
  const [text, setText] = useState("");
  const r = t.live;
  useEffect(() => {
    if (!r || r.status !== "running" || r.headline?.now) return;
    let on = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const ask = () => pcLive(r.id).then((x) => on && setText(x.text), () => undefined).finally(() => { if (on) timer = setTimeout(ask, LIVE_EVERY_MS); });
    ask();
    return () => { on = false; clearTimeout(timer); };
  }, [r?.id, r?.status, r?.headline?.now]);
  return <p className="muted ph-one" data-mark="live">› {oneLine(liveLine(r, text))}</p>;
}

// Sends to the task's own session (a resume; bridge runs.py _message), marked personal
function ContinueBox({ t, onThread, children }: { t: HomeTask; onThread?: () => void; children?: (text: string, clear: () => void) => ReactNode }) {
  const [text, setText] = useKept(`personal.${t.key}`);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const can = !!t.sessionId && !!t.machine;
  async function send() {
    if (!can) return setError("This task has no session yet: wait for its first turn to start.");
    if (!text.trim()) return setError("Write what the task should do next first.");
    setBusy(true);
    try {
      await sendMessage(t.machine, t.sessionId, t.cwd, text.trim(), undefined, { personal: true });
      setText("");
    } catch (e) {
      setError(String((e as { code?: string }).code ?? e));
    }
    setBusy(false);
  }
  return (
    <div className="ph-continue">
      <textarea rows={2} value={text} aria-label={`Continue ${t.title}`} placeholder={`Continue this task… (${sendKeyHint()})`}
        onKeyDown={onSendKey(send, busy)} onChange={(e) => (setText(e.target.value), setError(""))} />
      {error && <p className="bad small">{error}</p>}
      <div className="ph-buttons">
        <button className="primary" disabled={busy} onClick={send}>Send</button>
        {onThread && <button className="chip" onClick={onThread}>Open thread</button>}
        {children?.(text, () => setText(""))}
      </div>
    </div>
  );
}

// Closes a task that needs you: Done on its mark, no message to the session. The task leaves "needs you" when the bridge
// has written the mark; a bridge that does not answer in 15 s is said so and the button works again.
const CLOSE_WAIT_MS = 15000;
function OkClose({ t, onSent }: { t: HomeTask; onSent?: () => void }) {
  const [state, setState] = useState<"" | "closing" | "late">("");
  const [error, setError] = useState("");
  useEffect(() => {
    if (state !== "closing") return;
    const id = setTimeout(() => setState("late"), CLOSE_WAIT_MS);
    return () => clearTimeout(id);
  }, [state]);
  const can = !!t.sessionId && !!t.machine;
  function close() {
    setError("");
    setState("closing");
    setPersonal(t.machine, t.sessionId, { done: true }).then(() => onSent?.(), (e) => (setState(""), setError(`Not closed: ${String((e as { code?: string }).code ?? (e as Error).message ?? e)}`)));
  }
  return <>
    <button className="chip ph-ok" data-mark="ok-close" disabled={!can || state === "closing"} onClick={close}
      title={can ? "Close this task: it moves to done and nothing is sent to its session" : "This task has no session yet: wait for its first turn to start"}>
      {state === "closing" ? "closing" : "OK, close"}
    </button>
    {state === "late" && <span className="bad small" role="status">Not closed yet: the bridge on {t.machine} has not answered.</span>}
    {error && <span className="bad small" role="status">{error}</span>}
  </>;
}

function useThread(t: HomeTask, given?: Thread): Thread | string | null {
  const [got, setGot] = useState<Thread | string | null>(null);
  const shape = `${t.sessionId} ${t.last?.id ?? ""} ${t.last?.status ?? ""} ${t.session?.lastAt ?? ""}`; // read again when the talk moves
  useEffect(() => {
    if (given) return setGot(given);
    if (!t.sessionId) return setGot("This task has no session yet: its first turn is starting.");
    let on = true;
    bridgePostAny<Thread>("/text", { thread: t.sessionId }).then((r) => on && setGot(r.answer), (e) => on && setGot(String(e.message ?? e)));
    return () => { on = false; };
  }, [shape]);
  return got;
}

function ThreadView({ task: t, onBack, given, focusBox = 0 }: { task: HomeTask; onBack: () => void; given?: Thread; focusBox?: number }) {
  const thread = useThread(t, given);
  const boxRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!focusBox) return;
    // after the popup closes (it gives the focus back to the body first)
    const id = requestAnimationFrame(() => requestAnimationFrame(() => boxRef.current?.querySelector("textarea")?.focus()));
    return () => cancelAnimationFrame(id);
  }, [focusBox, t.key]);
  const [said, setSaid] = useState("");
  // OK, close in the thread: back to Home once the task shows done, so Home never shows it as "needs you" again
  const [closing, setClosing] = useState(false);
  useEffect(() => { if (closing && t.state === "done") onBack(); }, [closing, t.state]);
  const started = t.runs.at(-1)?.startedAt ?? t.runs.at(-1)?.createdAt ?? t.session?.startedAt ?? "";
  const strip = typeof thread === "object" && thread ? contextStrip(thread, started ? tm(started) : "") :
    contextStrip({ cwd: t.cwd, read: [], wrote: [], first: t.session?.firstPrompt ?? "", sessionId: t.sessionId }, started ? tm(started) : "");
  const act = (what: string, p: Promise<unknown>, after?: () => void) =>
    p.then(() => (setSaid(what), after?.()), (e) => setSaid(`${what} failed: ${String((e as Error).message ?? e)}`));
  return (
    <div className="ph ph-thread" data-personal-thread={t.sessionId}>
      <nav className="muted ph-crumb">
        <button className="ph-back" onClick={onBack}>Home</button> › {t.title}
      </nav>
      <div className="ph-card ph-strip" data-mark="context">
        <b>Context</b>
        {strip.map((x) => (
          <span key={x.k} className="ph-strip-item" title={x.full?.join("\n")}>
            <span className="muted">{x.k}</span> {x.k === "session" ? <code>{x.v}</code> : x.v}
          </span>
        ))}
      </div>
      <div className="ph-card ph-talk" data-mark="talk">
        {typeof thread === "string" && <p className="muted">{thread}</p>}
        {thread === null && <p className="muted">asking the PC for the talk</p>}
        {typeof thread === "object" && thread?.turns.map((x) => (
          <div key={x.n} className="ph-turn">
            <div className="ph-you"><span className="chip">You</span> <Clamp lines={6}><Md text={x.prompt} cwd={thread.cwd} /></Clamp></div>
            {x.text && <div className="ph-claude"><span className="chip second">Claude</span> <Clamp lines={12}><Md text={x.text} cwd={thread.cwd} /></Clamp></div>}
          </div>
        ))}
        {t.live?.status === "running" && <LiveText run={t.live.id} cwd={t.cwd} />}
        {t.live && t.live.status !== "running" && <p className="muted small">your message is {t.live.status}{t.live.waitReason ? ` (${t.live.waitReason})` : ""}</p>}
      </div>
      <div className="ph-card ph-needs-box" ref={boxRef}>
        <ContinueBox t={t}>{(forkText, clear) => <>
          <button className="chip second" disabled={!t.live} title={t.live ? "Stop the turn that runs now" : "Nothing runs now"}
            onClick={() => t.live && act("Stop sent", stopRun(t.live.machine, t.live.id))}>Stop</button>
          <button className="chip" disabled={!t.sessionId} title="A new session that goes on from a copy of this talk, with the text in the box"
            onClick={() => forkText.trim() ? act("Fork sent: it shows on Home as its own task", sendMessage(t.machine, t.sessionId, t.cwd, forkText.trim(), undefined, { personal: true, forkSession: true }), clear)
              : setSaid("Write what the fork should do in the box first.")}>Fork</button>
          {t.state === "needs" ? <OkClose t={t} onSent={() => setClosing(true)} /> :
            <button className="chip" disabled={!t.sessionId} onClick={() => act(t.state === "done" ? "Opened again" : "Done", setPersonal(t.machine, t.sessionId, { done: t.state !== "done" }))}>
              {t.state === "done" ? "Open again" : "Done"}
            </button>}
          <button className="chip" disabled={!t.sessionId} title="Agent work from now on: it leaves Home and its Personal tag goes"
            onClick={() => act("Moved to Agent governor", setPersonal(t.machine, t.sessionId, { on: false }), onBack)}>Move to Agent</button>
        </>}</ContinueBox>
        {said && <p className="small" role="status">{said}</p>}
      </div>
    </div>
  );
}
