// G8 to G10 (builder 3): a plan's pane in the Office (the owner, 2026-12-30: "Check the current fullscreen office (I
// called frontoffice) functionals compare to my main dashboard (I called backoffice)"; G8, G9, G10 "A. Build in the
// Office"; how: "B. Office-made controls per gap"). Opened from a floor corner's Plan and the run strip's Move the phase
// (tab "phase"). One tab is one job on one screen: Phase (G8: phase move, status, rename, copy link, delete), Steps (G9),
// and the work board (G10): Now, Files, Harness, Ledger, Message, Versions, Decisions. Each control sends the same order
// as the Plans page (Plans.tsx, PlanParts.tsx and their helpers in data.ts).
import { useEffect, useState } from "react";
import { OfficePane } from "./OfficePane";
import { isArchived, isClosed, renamePlan, sendPhaseOrder, setPlanStatus, statusWord, useLedger, usePlan, usePlanInbox, usePlanRuns, usePlanVersions,
  type Plan, type PlanVersion, type Run } from "./data";
import { PHASES, phaseName, phaseOf, phaseOrder } from "./phases";
import { refusalNow } from "./ledger";
import { NAME_LIMIT, nameLength, planLink, renameFields, tooLong } from "./planName";
import { deleteRecords, linkedRecords, stopRunning, type Linked } from "./links";
import { Armed, Note, Part, errText } from "./OfficeB3Bits";
import { StepsTab } from "./OfficeB3Steps";
import { DecisionsTab, FilesTab, HarnessTab, LedgerTab, MessageTab, NowTab, VersionsTab } from "./OfficeB3Board";
import "./office-b3.css";

const TABS = [["phase", "Phase"], ["steps", "Steps"], ["now", "Now"], ["files", "Files"], ["harness", "Harness"], ["ledger", "Ledger"],
  ["message", "Message"], ["versions", "Versions"], ["decisions", "Decisions"]] as const;
type Tab = (typeof TABS)[number][0];

export function PlanPane({ id, tab, onClose, onBack }: { id: string; tab?: string; onClose: () => void; onBack?: () => void }) {
  const plan = usePlan(id);
  const runs = usePlanRuns(id), items = usePlanInbox(id);
  const versions = usePlanVersions(plan ? id : undefined, [plan?.current, plan?.chosen]);
  const [t, setT] = useState<Tab>(() => (TABS.some(([k]) => k === tab) ? (tab as Tab) : "now"));
  const title = plan ? plan.title : plan === null ? "Plan not found" : "Plan";
  const ph = plan ? phaseOf(plan) : null;
  const cur = versions?.find((v) => v.n === plan?.current && !v.slim && v.parts) ?? versions?.filter((v) => v.parts && !v.slim).sort((a, b) => b.n - a.n)[0];
  return (
    <OfficePane kind="plan" label="Plan" title={title} onClose={onClose} onBack={onBack} wide
      extra={plan && ph ? <span className="b3-chips"><span className={"oo-ph " + ph}>{phaseName(ph)}</span><span className="b3-chip" data-b3-status>{statusWord(plan)}</span><span className="b3-chip">v{plan.current}</span></span> : null}>
      {plan === undefined && <p className="b3-note" aria-busy="true">Reading the plan</p>}
      {plan === null && <p className="b3-bad">No bridge has this plan.</p>}
      {plan && (
        <>
          <div className="oo-tabs" role="tablist" aria-label="Plan parts">
            {TABS.map(([k, name]) => (
              <button key={k} role="tab" aria-selected={t === k} className="oo-b oo-st" data-b3-tab={k} onClick={() => setT(k)}>{name}</button>
            ))}
          </div>
          <div className="b3-body" data-b3-on={t}>
            {t === "phase" && <PhaseTab plan={plan} runs={runs} v={cur} onGone={onClose} />}
            {t === "steps" && (cur ? <StepsTab plan={plan} v={cur} runs={runs} items={items} goPhase={() => setT("phase")} /> : <Reading />)}
            {t === "now" && (cur ? <NowTab plan={plan} v={cur} runs={runs} items={items} goPhase={() => setT("phase")} /> : <Reading />)}
            {t === "files" && <FilesTab plan={plan} runs={runs} items={items} versions={versions} v={cur} />}
            {t === "harness" && (cur ? <HarnessTab plan={plan} v={cur} /> : <Reading />)}
            {t === "ledger" && <LedgerTab plan={plan} v={cur} />}
            {t === "message" && <MessageTab plan={plan} runs={runs} />}
            {t === "versions" && (versions ? <VersionsTab plan={plan} versions={versions} /> : <Reading />)}
            {t === "decisions" && (versions ? <DecisionsTab plan={plan} versions={versions} items={items} /> : <Reading />)}
          </div>
        </>
      )}
    </OfficePane>
  );
}

const Reading = () => <p className="b3-note" aria-busy="true">Reading the plan's versions</p>;

// G8: the plan's head, as the phase chip's popup (Plans.tsx StatusBar) and the plan's … menu (Rename, Copy link, Delete)
function PhaseTab({ plan, runs, v, onGone }: { plan: Plan; runs: Run[]; v?: PlanVersion; onGone: () => void }) {
  const [note, setNote] = useState(""), [bad, setBad] = useState("");
  const fail = (e: unknown) => setBad(errText(e));
  const now = phaseOf(plan);
  const at = PHASES.findIndex((p) => p.id === now);
  const mine = runs.filter((r) => r.planId === plan.id && r.phaseOrder);
  const going = mine.some((r) => r.status === "new" || r.status === "running");
  const refused = mine.filter((r) => r.status === "failed" && r.action === "phase").sort((a, b) => (b.createdAt ?? "").localeCompare(a.createdAt ?? ""))[0];
  const led = useLedger(plan.id);
  const features = (v?.parts?.board?.product ?? []).map((f) => f.feature);
  const why = refused ? refusalNow(refused.error ?? "", refused.phase, now, led, features) : "";
  const closed = isClosed(plan), arch = isArchived(plan);
  return (
    <>
      <Part id="phase" head="Phase" band="info" extra={phaseName(now)}>
        <div className="b3-row" role="group" aria-label="Move the phase">
          {PHASES.map((p, i) => (
            <button key={p.id} className={p.id === now ? "oo-b oo-go" : "oo-b oo-st"} aria-pressed={p.id === now} disabled={going || p.id === now} title={p.means}
              data-b3={"phase-" + p.id} onClick={() => sendPhaseOrder(plan, p.id, phaseOrder(p.id)).then(() => setNote(`Move to ${p.name} sent`), fail)}>
              {p.id === now ? p.name : i < at ? `Back to ${p.name}` : `Move to ${p.name}`}
            </button>
          ))}
        </div>
        {going && <p className="b3-note">Order sent</p>}
        {!going && why && <p className="b3-bad" data-refused={refused?.id}>Phase move refused: {why}</p>}
      </Part>
      <Part id="status" head="Status" band="hold" extra={statusWord(plan)}>
        <div className="b3-row" role="group" aria-label="Status" title="A label only: nothing on the plan stops; an archived plan is in no report">
          <button className={!closed ? "oo-b oo-go" : "oo-b oo-st"} aria-pressed={!closed} disabled={!closed} data-b3="status-open" onClick={() => setPlanStatus(plan.id, "open").then(() => setNote("Opened"), fail)}>Open</button>
          <button className={closed && !arch ? "oo-b oo-go" : "oo-b oo-st"} aria-pressed={closed && !arch} disabled={closed && !arch} data-b3="status-closed" onClick={() => setPlanStatus(plan.id, "closed").then(() => setNote("Closed"), fail)}>Close</button>
          <button className={arch ? "oo-b oo-go" : "oo-b oo-st"} aria-pressed={arch} disabled={arch} data-b3="status-archived" onClick={() => setPlanStatus(plan.id, "archived").then(() => setNote("Archived"), fail)}>Archive</button>
        </div>
        {closed && plan.closeNote && <p className="b3-note">closed: {plan.closeNote}</p>}
      </Part>
      <Part id="name" head="Name and link">
        <Rename plan={plan} onSaved={() => setNote("Renamed")} />
        <CopyLink id={plan.id} />
      </Part>
      <DeletePart plan={plan} onGone={onGone} />
      <p><Note text={note} /> <Note text={bad} bad /></p>
    </>
  );
}

function Rename({ plan, onSaved }: { plan: Plan; onSaved: () => void }) {
  const [text, setText] = useState(plan.title), [busy, setBusy] = useState(false), [bad, setBad] = useState("");
  useEffect(() => setText(plan.title), [plan.title]);
  const first = plan.firstTitle ?? plan.title, over = tooLong(text);
  const save = () => {
    const f = renameFields(plan, text);
    if (!f || over) return;
    setBusy(true);
    renamePlan(plan.id, f).then(() => (setBusy(false), onSaved()), (e) => (setBusy(false), setBad(errText(e))));
  };
  return (
    <div className="b3-row">
      <input type="text" className="b3-grow" aria-label="Plan name" value={text} placeholder={first} disabled={busy}
        title={`Blank puts the first name back: ${first}`} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && save()} />
      <button className="oo-b oo-go" data-b3="rename" disabled={busy || over || !renameFields(plan, text)} onClick={save}>{busy ? "Saving" : "Rename"}</button>
      <span className={over ? "b3-bad" : "b3-note"}>{nameLength(text)} of {NAME_LIMIT}</span>
      <Note text={bad} bad />
    </div>
  );
}

function CopyLink({ id }: { id: string }) {
  const link = window.location.origin + planLink(id);
  const [said, setSaid] = useState("");
  const copy = () => navigator.clipboard.writeText(link).then(() => (setSaid("Copied"), setTimeout(() => setSaid(""), 2000)), () => setSaid(link));
  return (
    <div className="b3-row">
      <button className="oo-b oo-st" data-b3="copy-link" title={link} onClick={copy}>Copy link</button>
      {said && <span className="b3-note b3-sel" data-b3-said="copy">{said}</span>}
    </div>
  );
}

// Delete (the plan's … menu, MoreMenu.tsx): the plan and its linked records, listed first; the second press moves them to
// the 7 day Trash and stops what runs (links.ts), as the backoffice does
function DeletePart({ plan, onGone }: { plan: Plan; onGone: () => void }) {
  const [list, setList] = useState<Linked[] | null>(null), [busy, setBusy] = useState(false), [bad, setBad] = useState("");
  const look = () => { setBusy(true); setBad(""); linkedRecords(`plans/${plan.id}`).then((l) => (setList(l), setBusy(false)), (e) => (setBad(errText(e)), setBusy(false))); };
  const go = async () => {
    if (!list) return;
    setBusy(true);
    try {
      await stopRunning(list);
      await deleteRecords(list.map((x) => x.path), { label: list[0]?.label || list[0]?.path });
      onGone();
    } catch (e) { setBad(errText(e)); setBusy(false); }
  };
  const running = list?.filter((x) => x.running !== undefined).length ?? 0;
  return (
    <Part id="delete" head="Delete" band="bad" extra={list ? `${list.length} records` : undefined}>
      {!list ? <button className="oo-b oo-stop" data-b3="delete" disabled={busy} onClick={look}>{busy ? "Listing" : "Delete the plan"}</button> : (
        <>
          <p className="b3-note">The plan, its versions, steps, questions and runs go to the Trash for 7 days{running ? `; ${running} running, stopped` : ""}.</p>
          <div className="b3-row">
            <Armed label={`Move ${list.length} to Trash`} again={`Press again: ${list.length} to Trash`} data="delete-go" disabled={busy} onGo={go} />
            <button className="oo-b oo-st" disabled={busy} onClick={() => setList(null)}>Cancel</button>
          </div>
        </>
      )}
      <Note text={bad} bad />
    </Part>
  );
}
