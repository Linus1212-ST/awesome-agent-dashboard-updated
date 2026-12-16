// The Office (plan 0fc31c73, the owner 2026-12-16: "ok great, start working on this look and all the building and office
// plan, I want to have the final working result"). A 2.5D town drawn by our engine (picked "A. Our engine (Phế Thổ wgpu)")
// on a warm cream base ("Warm light, cream"); pixel is gone ("I don't want pixel anymore").
// 3 levels ("Keep this 3-level flow"): 1 Town, a tower per project -> 2 Building, a floor per plan -> 3 Floor with a
// List / Office switch ("put it in another switch for the floor view"). List: "the roles goes in a horizontal line at the
// top, then click in each role will display the list of runs, then click in a run will show a sub rectangle window of
// detailed results and use pagination as current run to show multiple rounds of run's result". Office: the approved v5
// floor (office3d/floorSim.ts). What waits for you opens with big Answer / Approve on every level ("least complex on
// the screen"). XP only from results you approved (office.ts).
import { useEffect, useMemo, useRef, useState } from "react";
import { sendAsk, sendMessage, setLead, setOfficeRole, stopRun, useCommand, useLeads, useAllPlans, useAllSteps, useCheckRuns, useInbox, useOfficeRoles, usePlanCopies, usePlanInbox, usePlanMoves, usePlanPicks,
  usePlanResults, usePlanRuns, usePlanSteps, usePlanVersions, useProjects, useResultItems, useRuns, type InboxItem, type Plan, type PlanStep, type Run, type RunWith } from "./data";
import { RunWithPicker } from "./Runs";
import { onSendKey, sendKeyHint } from "./sendKey";
import { ACTS, TurnRow } from "./TurnRow";
import { StepChain } from "./StepChain";
import { needsOf } from "./needs";
import { PcText } from "./FileView";
import { dur, type OAsk } from "./office";
import { ROLE_COLOUR, ROLE_LIST, ROLE_NAME, XP_LEVEL, floorRoles, isOpen, level, runKind, runName, sampleTown, streak, tapsOf, towersOf, working, xpOfPlans, type Role, type Tower } from "./office3d/model";
import type { Stage } from "./office3d/stage";
const VIEW_W = 1280, VIEW_H = 720;
const LEAVE_MS = 300; // the dive out of a level, before the next level zooms in (office-warm.css ow-leave-*) // the engine view (office3d/stage.ts), loaded only when the Office opens
import "./office-warm.css";

type Where = { at: "town" } | { at: "building"; project: string } | { at: "floor"; project: string; plan: string; view: "list" | "office" };
const KEY = "aad.office.where";
const nowSec = () => Date.now() / 1000;
const oask = (x: InboxItem): OAsk => ({ id: x.id, kind: x.kind === "result" ? "result" : "question", s: (x.sessionId ?? "").slice(0, 6), step: x.stepId || undefined,
  a: Date.parse(x.createdAt) / 1000, b: null, title: x.title, ok: false });
const ago = (iso?: string) => { const t = iso ? Date.parse(iso) : NaN; return Number.isFinite(t) ? dur(Math.max(0, nowSec() - t / 1000)) + " ago" : ""; };
const STATE_WORD: Record<string, string> = { new: "starting", waiting: "waiting", running: "at work", paused: "paused", stopping: "stopping", done: "done", stopped: "stopped", failed: "failed", lost: "lost", cancelled: "cancelled" };

/** A canvas with our engine on it; the scene runs while it is shown. */
function EngineView({ run, label, children, onTap }: { run: (st: Stage) => Promise<{ stop: () => void } | void>; label: string; children?: React.ReactNode; onTap?: (vx: number, vy: number) => void }) {
  const cv = useRef<HTMLCanvasElement>(null);
  const [err, setErr] = useState("");
  const [backend, setBackend] = useState("");
  useEffect(() => {
    let st: Stage | null = null, scene: { stop: () => void } | void, gone = false;
    (async () => {
      try {
        const { openStage } = await import("./office3d/stage");
        st = await openStage(cv.current!);
        if (gone) { st.stop(); return; }
        setBackend(st.backend);
        scene = await run(st);
        if (gone) scene?.stop();
      } catch (e) { setErr(String(e)); }
    })();
    return () => { gone = true; scene?.stop(); st?.stop(); };
  }, [run]);
  return (
    <div className="ow-stage" data-backend={backend} aria-label={label}
      onClick={(e) => { if (!onTap) return; const r = cv.current!.getBoundingClientRect(); onTap((e.clientX - r.left) * VIEW_W / r.width, (e.clientY - r.top) * VIEW_H / r.height); }}>
      <canvas ref={cv} width={VIEW_W} height={VIEW_H} />
      {children}
      {err && <p className="bad small ow-err">The drawing could not start: {err}</p>}
    </div>
  );
}

/** Wait for you: every open item, with big Answer / Approve. */
function Waits({ items, plans }: { items: InboxItem[]; plans: Plan[] }) {
  const [open, setOpen] = useState(false);
  if (!items.length) return <span className="ow-chip ow-calm" data-waits="0">Nothing waits</span>;
  return (
    <>
      <button className="ow-chip ow-wait" data-waits={items.length} onClick={() => setOpen(!open)}>{items.length} waiting for you</button>
      {open && (
        <div className="ow-panel" role="dialog" aria-label="What waits for you">
          <div className="ow-panel-head"><b>What waits for you</b><button onClick={() => setOpen(false)}>Close</button></div>
          {items.map((x) => <div key={x.id} className="ow-wait-row"><div className="muted small">{plans.find((p) => p.id === x.planId)?.title ?? "No plan"}</div>
            <TurnRow x={oask(x)} T={nowSec()} turn={{ items, plan: plans.find((p) => p.id === x.planId), acts: ACTS }} /></div>)}
        </div>
      )}
    </>
  );
}

function Path({ w, towers, plans, go }: { w: Where; towers: Tower[]; plans: Plan[]; go: (w: Where) => void }) {
  const t = w.at !== "town" ? towers.find((x) => x.id === w.project) : undefined;
  const p = w.at === "floor" ? plans.find((x) => x.id === w.plan) : undefined;
  return (
    <nav className="ow-path" aria-label="Where you are">
      {w.at !== "town" && <button className="ow-back" onClick={() => go(w.at === "floor" ? { at: "building", project: w.project } : { at: "town" })}>‹ Back</button>}
      <button className="ow-crumb" onClick={() => go({ at: "town" })}>Town</button>
      {t && <>› <button className="ow-crumb" onClick={() => go({ at: "building", project: t.id })}>{t.name}</button></>}
      {p && <>› <span className="ow-crumb on">{p.title}</span></>}
    </nav>
  );
}

function GameBar({ items }: { items: [string, string][] }) {
  return <div className="ow-game">{items.map(([k, v]) => <span key={k} className="ow-stat"><span className="muted">{k}</span> <b>{v}</b></span>)}</div>;
}

export function OfficeWarm({ plans: _shown, onOpenItem }: { plans: Plan[]; onOpenItem?: (id: string) => void }) {
  const projects = useProjects(), all = useAllPlans(), live = useRuns(), inbox = useInbox(), results = useResultItems(), steps = useAllSteps(), checks = useCheckRuns();
  const [w, setW] = useState<Where>(() => { try { return JSON.parse(sessionStorage.getItem(KEY) ?? "") as Where; } catch { return { at: "town" }; } });
  const goNow = (x: Where) => { setW(x); try { sessionStorage.setItem(KEY, JSON.stringify(x)); } catch { /* no storage */ } };
  const plans = all ?? [];
  // zoom (the owner, 2026-12-16: "I want the zoom in animation goes from building view to floor view then to office view, and
  // the zoom out animation in each transition"; then "I'll need the animation from town to inside building to inside floor"):
  // a step down first dives the camera into the tapped tower or floor (the view grows past the screen and fades), then the
  // inside grows in from that point; a step back shrinks the view into the point it came from, then the outside comes back
  const depthOf = (x: Where) => (x.at === "town" ? 0 : x.at === "building" ? 1 : 2);
  const depth = depthOf(w);
  const prevDepth = useRef(depth), origin = useRef("50% 40%"), entry = useRef<string[]>(["50% 40%", "50% 40%", "50% 40%"]);
  const [leave, setLeave] = useState<"" | "in" | "out">("");
  const dir = depth > prevDepth.current ? "in" : depth < prevDepth.current ? "out" : "";
  useEffect(() => { prevDepth.current = depth; }, [depth]);
  const still = () => typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
  const go = (x: Where) => {
    const d = depthOf(x);
    if (d === depth || still()) { if (d > depth) entry.current[d] = origin.current; goNow(x); return; }
    if (leave) return; // one move at a time
    if (d > depth) entry.current[d] = origin.current; else origin.current = entry.current[depth];
    setLeave(d > depth ? "in" : "out");
    setTimeout(() => { setLeave(""); goNow(x); }, LEAVE_MS);
  };
  const zoom = (node: React.ReactNode) => (
    <div className="ow-zoomwrap" onClickCapture={(e) => { if (leave) { e.stopPropagation(); return; } const r = e.currentTarget.getBoundingClientRect(); origin.current = `${Math.round((e.clientX - r.left) / r.width * 100)}% ${Math.round((e.clientY - r.top) / r.height * 100)}%`; }}>
      <div key={depth + ":" + (w.at !== "town" ? w.project : "") + ":" + (w.at === "floor" ? w.plan : "")} className={"ow-zoom " + (leave ? "leave-" + leave : dir)} data-zoom={leave ? "leave-" + leave : dir || "none"} style={{ transformOrigin: origin.current }}>{node}</div>
    </div>
  );
  const open = useMemo(() => (inbox ?? []).filter(isOpen), [inbox]);
  const [tick, setTick] = useState(0);
  useEffect(() => { const i = setInterval(() => setTick((n) => n + 1), 30000); return () => clearInterval(i); }, []);
  const now = useMemo(nowSec, [tick, live]);
  const towers = useMemo(() => towersOf(projects ?? [], plans, live ?? [], open, now), [projects, plans, live, open, now]);
  const xp = useMemo(() => (results && steps && checks ? xpOfPlans(plans, steps, checks, results, now) : null), [plans, steps, checks, results, now]);
  if (!projects || !all) return <p className="muted">Loading the town</p>;
  // a short read gap (the plan list refreshing) never moves you: the place waits, with a way back
  const gap = (what: string) => <div className="ow"><Path w={{ at: "town" }} towers={towers} plans={plans} go={go} /><p className="muted">Reading {what}</p><button className="ow-back" onClick={() => go({ at: "town" })}>‹ Back to the town</button></div>;
  if (w.at !== "town" && !towers.some((t) => t.id === w.project)) return gap("the project");
  const sumXp = (ps: Plan[]) => ps.reduce((a, p) => a + (xp?.[p.id]?.xp ?? 0), 0);
  const daysOf = (ps: Plan[]) => ps.flatMap((p) => xp?.[p.id]?.days ?? []);
  const header = (waits: InboxItem[], game: [string, string][]) => (
    <div className="ow-head"><Path w={w} towers={towers} plans={plans} go={go} /><div className="ow-head-right"><Waits items={waits} plans={plans} /></div><GameBar items={game} /></div>
  );
  if (w.at === "town") {
    const total = sumXp(plans);
    const best = xp ? [...plans].sort((a, b) => (xp[b.id]?.week ?? 0) - (xp[a.id]?.week ?? 0))[0] : undefined;
    return zoom(
      <div className="ow" data-office="town">
        {header(open, xp ? [["Company level", String(level(total))], ["XP", `${total} (next level at ${level(total) * XP_LEVEL})`], ["Ship streak", `${streak(daysOf(plans), now)} days`],
          ["Team of the week", best && (xp[best.id]?.week ?? 0) > 0 ? `${best.title} (+${xp[best.id].week} XP)` : "no approved work this week"]] : [["XP", "reading"]])}
        <Town towers={towers} onPick={(id) => go({ at: "building", project: id })} />
        <p className="muted small ow-note">A tower is a project, a floor is a plan (newest on top), a lit window is a session at work now. Tap a tower to walk in.</p>
      </div>
    );
  }
  const tower = towers.find((t) => t.id === w.project)!;
  if (w.at === "building") {
    const pxp = sumXp(tower.plans);
    return zoom(
      <div className="ow" data-office="building" data-project={tower.id}>
        {header(open.filter((x) => tower.plans.some((p) => p.id === x.planId)), [["Level", `${level(pxp)} · ${pxp} XP`], ["Floors", String(tower.plans.length)]])}
        <ol className="ow-floors" data-floors={tower.plans.length}>
          {tower.plans.map((p, i) => {
            const f = tower.floors.find((x) => x.id === p.id)!, x = xp?.[p.id]?.xp ?? 0;
            return (
              <li key={p.id}>
                <button className="ow-floor" data-plan={p.id} onClick={() => go({ at: "floor", project: tower.id, plan: p.id, view: "office" })}>
                  <span className="ow-fl-n" title={`Floor ${tower.plans.length - i}`}>{tower.plans.length - i}</span>
                  <span className="ow-fl-title">{p.title}</span>
                  <span className="ow-fl-tags" title={`level ${level(x)}`}>
                    <span className="ow-tag">{p.status === "open" ? (p.phase ?? "explore") : "closed"}</span>
                    <span className="ow-tag">{x} XP</span>
                    {f.working > 0 && <span className="ow-tag ow-now" title={`${f.working} at work`}>▶{f.working}</span>}
                    {f.waits > 0 && <span className="ow-tag ow-waitt">{f.waits} waiting</span>}
                  </span>
                </button>
              </li>
            );
          })}
        </ol>
      </div>
    );
  }
  const plan = plans.find((p) => p.id === w.plan);
  if (!plan) return gap("the plan");
  return zoom(<Floor plan={plan} w={w} go={go} header={header} xp={xp?.[plan.id]} now={now} onOpenItem={onOpenItem} />);
}

function Town({ towers, onPick, sample = false }: { towers: Tower[]; onPick: (id: string) => void; sample?: boolean }) {
  const tags = useRef<Record<string, HTMLElement | null>>({});
  const scene = useRef<Awaited<ReturnType<typeof import("./office3d/town").runTown>> | null>(null);
  const shape = towers.map((t) => t.id + ":" + t.floors.length).join(",");
  const run = useMemo(() => async (st: Stage) => {
    const { runTown } = await import("./office3d/town");
    scene.current = await runTown(st, towers, tags.current);
    return scene.current;
  }, [shape]);
  useEffect(() => { scene.current?.set(towers); }, [towers]);
  return (
    <EngineView run={run} label="Town: one tower per project" onTap={(x, y) => { const id = scene.current?.hit(x, y); if (id && !sample) onPick(id); }}>
      {towers.map((t) => {
        const waits = t.floors.reduce((a, f) => a + f.waits, 0), at = t.floors.reduce((a, f) => a + f.working, 0);
        return (
          <button key={t.id} ref={(e) => { tags.current[t.id] = e; }} className="ow-label ow-tower-tag" data-tower={t.id} onClick={(e) => { e.stopPropagation(); if (!sample) onPick(t.id); }}>
            <i style={{ background: t.colour }} />{t.name} · {t.floors.length} floor{t.floors.length === 1 ? "" : "s"}
            {at > 0 && <u className="n">{at} at work</u>}{waits > 0 && <u className="w">{waits} wait{waits === 1 ? "s" : ""}</u>}
          </button>
        );
      })}
    </EngineView>
  );
}

function Floor({ plan, w, go, header, xp, now, onOpenItem }: { plan: Plan; w: Extract<Where, { at: "floor" }>; go: (w: Where) => void;
  header: (waits: InboxItem[], game: [string, string][]) => React.ReactNode; xp?: { xp: number; days: string[] }; now: number; onOpenItem?: (id: string) => void }) {
  const runs = usePlanRuns(plan.id), items = usePlanInbox(plan.id), taps = tapsOf(useOfficeRoles()), stepRows = usePlanSteps(plan.id);
  const versions = usePlanVersions(plan.id);
  const cur = versions?.find((v) => v.n === plan.current) ?? versions?.[0];
  const stepList = cur?.parts?.steps ?? [];
  const waits = (items ?? []).filter(isOpen);
  const roles = useMemo(() => floorRoles(plan, runs ?? [], waits.length, taps, now), [plan, runs, waits.length, JSON.stringify(taps), now]);
  const [role, setRole] = useState<Role>(() => (roles.find((r) => r.now > 0)?.role ?? "Leader"));
  const [pick, setPick] = useState<Run | null>(null);
  const done = stepList.filter((s) => stepRows?.find((r) => r.stepId === s.id)?.state === "done").length;
  const x = xp?.xp ?? 0;
  const game: [string, string][] = [["Level", `${level(x)} · ${x} XP`], ["Steps", `${done} of ${stepList.length}`]];
  const view = w.view;
  const sw = (v: "list" | "office") => go({ ...w, view: v });
  const row = roles.find((r) => r.role === role)!;
  return (
    <div className="ow" data-office="floor" data-plan={plan.id}>
      {header(waits, game)}
      <div className="ow-switch" role="tablist" aria-label="Floor view">
        <button role="tab" aria-selected={view === "list"} className={view === "list" ? "on" : ""} onClick={() => sw("list")}>List</button>
        <button role="tab" aria-selected={view === "office"} className={view === "office" ? "on" : ""} onClick={() => sw("office")}>Office</button>
      </div>
      {view === "office"
        ? <FloorOffice plan={plan} roles={roles} steps={stepList.length} done={done} onRole={(r) => { setRole(r); sw("list"); }} />
        : (
          <>
            <div className="ow-roles" role="tablist" aria-label="Roles">
              {roles.map((r) => (
                <button key={r.role} role="tab" title={ROLE_NAME[r.role]} aria-selected={r.role === role} className={"ow-role" + (r.role === role ? " on" : "")} data-role={r.role} onClick={() => { setRole(r.role); setPick(null); }}>
                  <span><i style={{ background: ROLE_COLOUR[r.role] }} /><b>{r.role}</b> {r.role === "PO" ? r.wait : r.runs.length}</span>
                  <span className="ow-role-marks">{r.now > 0 && <u className="n">▶{r.now}</u>}{r.failed > 0 && <u className="f">✕{r.failed}</u>}</span>
                </button>
              ))}
            </div>
            {role === "Leader" && <LeadSwitch plan={plan} />}
            {role === "PO"
              ? (waits.length ? waits.map((q) => <TurnRow key={q.id} x={oask(q)} T={now} turn={{ items: items ?? [], plan, onOpen: onOpenItem, acts: ACTS }} />) : <p className="muted">Nothing waits.</p>)
              : row.runs.length === 0 ? <p className="muted">No runs yet.</p>
              : (
                <ul className="ow-runs" data-runs={row.runs.length}>
                  {row.runs.map((r) => (
                    <li key={r.id}>
                      <button className={"ow-run " + r.status} data-run={r.id} data-kind={runKind(r)} onClick={() => setPick(r)}>
                        <b>{runName(r)}</b> <span className={"ow-tag st-" + r.status}>{STATE_WORD[r.status] ?? r.status}</span>
                        <span className="ow-run-head">{r.headline?.now || (r.ownerText || r.prompt || "").split("\n")[0] || r.action}</span>
                        <span className="muted small">{ago(r.startedAt ?? r.createdAt)}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            {pick && <div className="ow-shade" onClick={() => setPick(null)} />}
            {pick && <RunWindow plan={plan} run={pick} steps={stepList} runs={runs ?? []} role={role} sv={stepRows?.find((r) => r.stepId === (pick.stepId || pick.answerStep))} onClose={() => setPick(null)} />}
          </>
        )}
    </div>
  );
}

/** The run's window: a step shows its chain of replies, one page per round (StepChain, as the plan page pages them);
 * an attempt shows its own reply. The role can be changed here by a tap. */
function RunWindow({ plan, run, steps, runs, role, sv, onClose }: { plan: Plan; run: Run; steps: { id: string; title: string; needs?: string[] | null }[]; runs: Run[]; role: Role; sv?: PlanStep; onClose: () => void }) {
  const stepId = run.stepId || run.answerStep || "";
  const results = usePlanResults(stepId ? plan.id : undefined), copies = usePlanCopies(stepId ? plan.id : undefined), moves = usePlanMoves(stepId ? plan.id : undefined), picks = usePlanPicks(stepId ? plan.id : undefined);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { ref.current?.focus(); }, [run.id]);
  const title = steps.find((s) => s.id === stepId)?.title;
  return (
    <div className="ow-window" role="dialog" aria-label="Run details" tabIndex={-1} ref={ref} onKeyDown={(e) => e.key === "Escape" && onClose()} data-window={run.id}>
      <div className="ow-panel-head"><b>{runName(run)}{title ? ": " + title : ""}</b><button onClick={onClose}>Close</button></div>
      <p className="small">Session {(run.sessionId ?? "").slice(0, 8)} · {STATE_WORD[run.status] ?? run.status} · role{" "}
        <select aria-label="Role of this session" value={role} onChange={(e) => run.sessionId && setOfficeRole(run.sessionId, e.target.value as Role)}>
          {ROLE_LIST.map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
      </p>
      {stepId
        ? <StepChain plan={plan} stepId={stepId} steps={steps} needs={needsOf(steps as never, picks?.steps)} sv={sv} results={results} copies={copies} moves={moves} runs={runs} />
        : run.status === "done" || run.status === "lost" ? <PcText run={run.id} cwd={plan.cwd} /> : <p className="muted">{run.error || STATE_WORD[run.status] || run.status}</p>}
      {run.sessionId && <SessionActs plan={plan} run={run} />}
    </div>
  );
}

/** What acts on the run's session (kept from the old Office cards): Ask (a copy answers, the run goes on), Send a
 * message, Stop (two presses). */
function SessionActs({ plan, run }: { plan: Plan; run: Run }) {
  const [askId, setAskId] = useState("");
  const [text, setText] = useState("");
  const [armed, setArmed] = useState(false);
  const [note, setNote] = useState("");
  const [rw, setRw] = useState<RunWith>({});
  const ask = useCommand(askId) as null | { answer?: { text?: string; error?: string }; status?: string; error?: string };
  const live = LIVE_STATES.has(run.status), cwd = run.cwd ?? plan.cwd, sid = run.sessionId!;
  const act = async (f: () => Promise<unknown>, ok: string) => { try { await f(); setNote(ok); } catch (e) { setNote(String((e as { code?: string }).code ?? e)); } };
  const msg = () => act(() => sendMessage(run.machine, sid, cwd, text.trim(), rw), "Message sent: it reaches the session after its current turn.").then(() => setText(""));
  return (
    <div className="ow-acts-box">
      <div className="of-acts">
        <button data-act="ask" disabled={!!askId} onClick={() => act(async () => setAskId(await sendAsk({ machine: run.machine, sessionId: sid, cwd, planId: plan.id, step: run.stepId ?? "", runId: live ? run.id : "" }, "", rw)), "")}>Ask: what are you doing?</button>
        {live && <button data-act="stop" onClick={() => (armed ? act(() => stopRun(run.machine, run.id), "Stop sent.") : setArmed(true))}>{armed ? "Press again to stop this run" : "Stop this run"}</button>}
      </div>
      {askId && <p className="small" data-ask={ask?.answer ? "answered" : "waiting"}>{ask?.answer ? (ask.answer.text || ask.answer.error) : "Asking. A copy of the session reads the question and answers here; the run goes on."}</p>}
      <textarea rows={2} value={text} placeholder={`A message to this session (${sendKeyHint()})`} onChange={(e) => setText(e.target.value)} onKeyDown={onSendKey(msg, !text.trim())} />
      <RunWithPicker box={run.machine} value={rw} onChange={setRw} compact />
      <div className="of-acts"><button data-act="msg" disabled={!text.trim()} onClick={msg} title={sendKeyHint()}>Send a message</button></div>
      {note && <p className="muted small">{note}</p>}
    </div>
  );
}
const LIVE_STATES = new Set(["new", "waiting", "running", "paused", "stopping"]);

/** Who picks the next step (kept from the old room lead card): the rules, or the plan's own session. */
function LeadSwitch({ plan }: { plan: Plan }) {
  const on = !!useLeads()[plan.id];
  return (
    <div className="ow-lead" data-lead={String(on)} title="Off: steps start in the plan's order. On: when two or more steps may start, the plan's own session picks one and says why.">
      <span>Next step: {on ? "the Leader picks" : "plan order"}</span>
      <button data-act="lead" onClick={() => setLead(plan.id, !on)}>{on ? "Use plan order" : "Let the Leader pick"}</button>
    </div>
  );
}

function FloorOffice({ plan, roles, steps, done, onRole }: { plan: Plan; roles: ReturnType<typeof floorRoles>; steps: number; done: number; onRole: (r: Role) => void }) {
  const tags = useRef<Record<string, HTMLElement | null>>({});
  const sim = useRef<Awaited<ReturnType<typeof import("./office3d/floorSim").runFloor>> | null>(null);
  const data = roles.map((r) => ({ role: r.role, now: r.now, failed: r.failed, runs: r.runs.length, wait: r.wait }));
  const at = roles.reduce((a, r) => a + r.now, 0), failed = roles.reduce((a, r) => a + r.failed, 0), waits = roles[0].wait;
  const board = { title: plan.title, l1: `${done} of ${steps} steps done · ${at} at work`, l2: `${failed} failed · ${waits} wait for you`, done: steps ? done / steps : 0 };
  const run = useMemo(() => async (st: Stage) => {
    const { runFloor } = await import("./office3d/floorSim");
    sim.current = await runFloor(st, board, data, tags.current);
    return sim.current;
  }, [plan.id, board.l1, board.l2]);
  useEffect(() => { sim.current?.set(data); }, [JSON.stringify(data)]);
  return (
    <EngineView run={run} label="Office view of this floor">
      {roles.map((r) => (
        <button key={r.role} ref={(e) => { tags.current[r.role] = e; }} className="ow-label ow-robot-tag" data-robot={r.role} onClick={() => onRole(r.role)} title={`${ROLE_NAME[r.role]}: open its runs`}>
          <i style={{ background: ROLE_COLOUR[r.role] }} />{r.role}
          {r.role === "PO" ? (r.wait ? <u className="w">{r.wait} wait</u> : null) : <>{r.now > 0 && <u className="n">▶{r.now}</u>}{r.failed > 0 && <u className="f">✕{r.failed}</u>}</>}
        </button>
      ))}
      <p className="ow-legend">White: a robot moving · grey: free</p>
    </EngineView>
  );
}

/** The guest's town: the made-up sample (10 projects, 3 plans each), never the owner's work. */
export function GuestTown() {
  const towers = useMemo(sampleTown, []);
  return <div className="ow" data-office="guest"><Town towers={towers} onPick={() => undefined} sample /></div>;
}
