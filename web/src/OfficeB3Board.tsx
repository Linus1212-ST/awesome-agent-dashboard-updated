// G10 (builder 3): the plan's work board in the Office (the owner, 2026-12-30, G10 "A. Build in the Office", "B. Office-made
// controls per gap"): Now (PlanParts.tsx ReportBoard "now" + UpdateBoardBar, Plans.tsx HeldSection), Files (Plans.tsx
// GenerateBox, GeneratedView.tsx), Harness (HarnessView.tsx), Ledger (LedgerView.tsx), the plan message box with its 6
// kinds (PlanParts.tsx PlanMessage), Versions (PlanParts.tsx Versions, Plans.tsx Choose this branch) and Decisions
// (PlanParts.tsx DecisionsSection). Same orders, same helpers.
import { useEffect, useRef, useState } from "react";
import { BESIDE_KINDS, PLAN_KINDS, chooseVersion, sendApproveGenerated, sendGenerate, sendLedger, sendPlanCheck, sendPlanMessage, tickHarness, unholdQuestion,
  updateBoard, useCommand, useHarness, useLedger, usePlanGenerated, usePlanSteps,
  type InboxItem, type Plan, type PlanKind, type PlanVersion, type Run } from "./data";
import { isWaiting } from "./Inbox";
import { boardGaps } from "./boardFormat";
import { runningNow } from "./cardLive";
import { openItems } from "./reportSort";
import { nextPhase } from "./planNext";
import { PHASES, phaseName, phaseOf } from "./phases";
import { approvals, approvedFiles, checkGenerate, compareBase, FORMATS, generateFolder, generatePrompt, kindName, lastOrder, PICK, relPath, resumePrompt, versionFolderOf,
  type Base, type Format, type GenerateCheck, type Kind } from "./planCheck";
import { approved, harnessCount } from "./harness";
import { buildLocked, closed, counts, featureRows, OP_NAME, resumeLedger, roundLine, slotOps, slotRow, type LedgerOp } from "./ledger";
import { openFile, PcText } from "./FileView";
import { Md } from "./Markdown";
import { dt } from "./fmt";
import { useDraft } from "./OfficeOrch";
import { RunWithPicker } from "./Runs";
import type { RunWith } from "./data";
import { useOfficeNav } from "./OfficePane";
import { Armed, Grow, Note, Part, Tiles, errText } from "./OfficeB3Bits";

const PAGE = 10;
const More = ({ shown, all, onMore }: { shown: number; all: number; onMore: () => void }) =>
  all > shown ? <button className="oo-b oo-st" data-b3="more" onClick={onMore}>Show {Math.min(PAGE, all - shown)} more of {all - shown}</button> : null;

// ---- Now: the board's glance, what needs you, Update board, questions on hold
export function NowTab({ plan, v, runs, items, goPhase }: { plan: Plan; v: PlanVersion; runs: Run[]; items: InboxItem[]; goPhase: () => void }) {
  const steps = usePlanSteps(plan.id) ?? [];
  const nav = useOfficeNav();
  const b = v.parts?.board;
  const rows = v.parts?.steps ?? [];
  const st = (id: string) => steps.find((x) => x.stepId === id)?.state ?? "next";
  const last = (id: string) => { const sv = steps.find((x) => x.stepId === id); return sv?.versions[sv.versions.length - 1]; };
  const done = rows.filter((r) => st(r.id) === "done"), failed = rows.filter((r) => st(r.id) === "failed");
  const nowRows = rows.filter((r) => ["now", "checking"].includes(st(r.id)));
  const nextRows = nowRows.length ? nowRows : rows.filter((r) => !["done", "failed"].includes(st(r.id))).slice(0, 1);
  const waiting = items.filter((i) => i.planId === plan.id && isWaiting(i));
  const open = rows.flatMap((r) => { const l = last(r.id); return l ? openItems(l.reply, l.report).map((t) => ({ id: r.id, t: t.split(" → ")[0] })) : []; });
  const running = runningNow(runs, plan.id);
  const feats = b?.product ?? [];
  const built = feats.filter((f) => f.steps.length && f.steps.every((s) => st(s) === "done")).length;
  const gaps = boardGaps(v.parts);
  const to = nextPhase(phaseOf(plan));
  const held = items.filter((q) => q.status === "held" && q.held);
  const [sent, setSent] = useState(""), [bad, setBad] = useState("");
  return (
    <>
      <Part id="glance" head="At a glance" band="info">
        <Tiles list={[[`${built} of ${feats.length}`, "features built"], [`${done.length} of ${rows.length}`, "steps done"], [failed.length, "failed"], [waiting.length, "questions"], [open.length, "open items"]]} />
        {b ? <p><b>For</b> {b.whatFor}</p> : <p className="b3-note">No board yet</p>}
        <p><b>Next</b> {nextRows.length ? nextRows.map((r) => `${r.id} ${r.title}${nowRows.length ? " (running)" : ""}`).join(" · ")
          : failed.length ? `run again ${failed.map((r) => r.id).join(", ")}` : rows.length ? `every step is done${to ? `: move on to ${phaseName(to)}` : ""}` : "no steps yet"}</p>
        {!nextRows.length && !failed.length && rows.length > 0 && to && <button className="oo-b oo-go" data-b3="move-on" onClick={goPhase}>Move to {phaseName(to)}</button>}
        <p><b>Running now</b> {running.length ? running.map((r) => `${r.stepId || "message"} on ${r.box}${r.since ? ` since ${dt(r.since)}` : ""}`).join(" · ") : "nothing"}</p>
      </Part>
      <Part id="needs" head="Needs you" band={failed.length + waiting.length + open.length ? "bad" : "go"} extra={`${failed.length + waiting.length + (open.length ? 1 : 0)}`}>
        {failed.length + waiting.length + open.length === 0 && <p className="b3-note">Nothing waits for you</p>}
        <ul className="b3-list">
          {failed.map((r) => <li key={r.id}><b>{r.id}</b> {r.title} failed</li>)}
          {waiting.slice(0, PAGE).map((q) => <li key={q.id}>question: {q.title} {nav && <button className="oo-b oo-st" data-b3="open-question" onClick={() => nav.openItem(q.id)}>Open</button>}</li>)}
          {open.slice(0, PAGE).map((o, i) => <li key={i}><b>{o.id}</b> {o.t}</li>)}
        </ul>
      </Part>
      <Part id="update-board" head="Board format" extra={gaps.length ? `${gaps.length} behind` : "up to date"}>
        <div className="b3-row">
          <button className="oo-b oo-go" data-b3="update-board" disabled={!!sent} title="One run to this plan's session that brings the board up to the latest format; nothing else changes"
            onClick={() => updateBoard(plan).then(() => setSent(`Sent ${new Date().toLocaleTimeString()}`), (e) => setBad(errText(e)))}>Update board</button>
          <Note text={sent} /> <Note text={bad} bad />
        </div>
        {gaps.length > 0 && <p className="b3-note">{gaps.join(" · ")}</p>}
      </Part>
      <HeldPart held={held} />
    </>
  );
}

function HeldPart({ held }: { held: InboxItem[] }) {
  const [bad, setBad] = useState(""), [back, setBack] = useState<string[]>([]);
  return (
    <Part id="held" head="Questions on hold" band="hold" extra={`${held.length}`}>
      {held.length === 0 && <p className="b3-note">None on hold</p>}
      {PHASES.filter((p) => held.some((q) => q.held!.phase === p.id)).map((p) => (
        <div key={p.id}>
          <b>back at {p.name}</b>
          <ul className="b3-list">
            {held.filter((q) => q.held!.phase === p.id).map((q) => (
              <li key={q.id} data-held={q.id}>{q.title} <span className="b3-note">held {dt(q.held!.at)}</span>{" "}
                <button className="oo-b oo-st" data-b3="bring-back" disabled={back.includes(q.id)} onClick={() => unholdQuestion(q).then(() => setBack([...back, q.id]), (e) => setBad(errText(e)))}>{back.includes(q.id) ? "Brought back" : "Bring back now"}</button>
              </li>
            ))}
          </ul>
        </div>
      ))}
      <Note text={bad} bad />
    </Part>
  );
}

// ---- Files: Generate and check, Approve the final result, the approved files
export function FilesTab({ plan, runs, items, versions, v }: { plan: Plan; runs: Run[]; items: InboxItem[]; versions: PlanVersion[] | null; v?: PlanVersion }) {
  const [kinds, setKinds] = useState<Kind[]>([]), [formats, setFormats] = useState<Format[]>([]), [base, setBase] = useState<Base>("last");
  const [note, setNote] = useDraft(`b3.generate.${plan.id}`);
  const [c, setC] = useState<GenerateCheck | null>(null), [ticked, setTicked] = useState<string[]>([]);
  const [said, setSaid] = useState(""), [bad, setBad] = useState("");
  const [w, setW] = useState<RunWith>({}); // the run-with pick, as the Plans page's GenerateBox
  const gen = usePlanGenerated(plan.id);
  const done = approvedFiles(gen);
  const going = runs.some((r) => r.planId === plan.id && (r.generate || r.planCheck) && (r.status === "new" || r.status === "running"));
  const approving = runs.some((r) => r.planId === plan.id && r.action === "approve_generated" && (r.status === "new" || r.status === "running"));
  const order = lastOrder(plan, runs);
  const slim = !!versions?.some((x) => x.slim);
  // as the Plans page: the compare text needs whole versions; a press while older ones are display rows runs by itself later
  const [waiting, setWaiting] = useState<null | { ks: Kind[]; n: string; fs: Format[]; b: Base }>(null);
  const kept = useRef(waiting); kept.current = waiting;
  const run = (ks: Kind[], n: string, fs: Format[], b: Base) => {
    const cb = compareBase(b, plan.current, versions);
    const text = generatePrompt(ks, n, generateFolder(plan), { formats: fs, current: plan.current, base: b, baseSays: cb.says, baseDiff: cb.diff });
    return sendGenerate(plan, ks, n, text, w, fs, b).then(() => (setC(null), setNote(""), setSaid("Generate sent")), (e) => setBad(errText(e)));
  };
  const generate = (ks: Kind[], n: string, fs: Format[], b: Base) => (slim ? setWaiting({ ks, n, fs, b }) : void run(ks, n, fs, b));
  useEffect(() => { const q = kept.current; if (!q || slim || !versions) return; kept.current = null; setWaiting(null); void run(q.ks, q.n, q.fs, q.b); }, [waiting, slim]); // eslint-disable-line react-hooks/exhaustive-deps
  const bases: Base[] = ["last", "product", ...Array.from({ length: Math.max(0, plan.current - 1) }, (_, i) => `v${i}` as Base)];
  const pending = c ? approvals(c, ticked, plan.id, plan.cwd, done) : [];
  const waitingFiles = c ? c.results.flatMap((r) => r.files).filter((f) => !done.has(relPath(f, plan.cwd)) && versionFolderOf(f, plan.id, plan.cwd)) : [];
  const files = v ? gen?.versions?.[`v${v.n}`] ?? [] : [];
  const tick = <T,>(list: T[], x: T, on: boolean) => (on ? [...list, x] : list.filter((y) => y !== x));
  return (
    <>
      <Part id="generate" head="Generate" band="go" extra={order ? `last: ${order.kinds.map(kindName).join(", ")}` : undefined}>
        <div className="b3-row" role="group" aria-label="What it shows">
          {PICK.map((k) => <label key={k.id} className="b3-lab" title={k.makes}><input type="checkbox" data-b3={"kind-" + k.id} checked={kinds.includes(k.id)} onChange={(e) => setKinds(tick(kinds, k.id, e.target.checked))} /> {k.name}</label>)}
        </div>
        {kinds.includes("compare") && (
          <label className="b3-lab">Compare with{" "}
            <select value={base} onChange={(e) => setBase(e.target.value as Base)}>
              {bases.map((x) => <option key={x} value={x}>{x === "last" ? `the version before (v${Math.max(0, plan.current - 1)})` : x === "product" ? "the product as it is now" : x}</option>)}
            </select>
          </label>
        )}
        <div className="b3-row" role="group" aria-label="Format">
          <span className="b3-lab">Format</span>
          {FORMATS.map((f) => <label key={f.id} className="b3-lab" title={f.makes}><input type="checkbox" checked={formats.includes(f.id)} onChange={(e) => setFormats(tick(formats, f.id, e.target.checked))} /> {f.name}</label>)}
        </div>
        <Grow label="What it is for" value={note} onChange={setNote} placeholder="What it is for (optional), e.g. the delete flow, phone width" />
        <div className="b3-row">
          <span className="b3-with" data-b3-with="generate"><RunWithPicker box={plan.machine} value={w} onChange={setW} fresh session={plan.sessionId} /></span>
          <button className="oo-b oo-go" data-b3="generate" disabled={going || !!waiting || !kinds.length} onClick={() => generate(kinds, note, formats, base)}>{going ? "Sent" : waiting ? "Waiting" : "Generate"}</button>
          <button className="oo-b oo-st" data-b3="generate-check" disabled={!order} onClick={() => order && setC(checkGenerate(plan, order, items))}>Check</button>
          <Note text={said} /> <Note text={bad} bad />
        </div>
      </Part>
      {c && (
        <Part id="generate-check" head="Check" band={c.missing.length ? "bad" : "go"} extra={c.missing.length ? `${c.missing.length} missing` : "all came back"}>
          {c.order.kinds.map((k) => (
            <div key={k}>
              <b>{kindName(k)}</b> <span className={(c.got[k] ?? []).length ? "b3-note" : "b3-bad"}>{(c.got[k] ?? []).length ? `${c.got[k]!.length} files` : "missing"}</span>
              <ul className="b3-list">
                {(c.got[k] ?? []).map((f) => {
                  const isDone = done.has(relPath(f, plan.cwd)), mine = versionFolderOf(f, plan.id, plan.cwd) !== null;
                  return (
                    <li key={f}>
                      <label className="b3-lab"><input type="checkbox" data-b3="approve-tick" disabled={isDone || !mine || approving} checked={isDone || ticked.includes(f)} onChange={(e) => setTicked(tick(ticked, f, e.target.checked))} />{" "}
                        <span>{f.split(/[\\/]/).pop()}</span></label>{" "}
                      <button className="oo-b oo-st" onClick={() => openFile(f, plan.cwd)} title={f}>Open</button>
                      <span className="b3-note"> {isDone ? "approved" : mine ? "waiting for approval" : "outside this plan's folder"}</span>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
          <div className="b3-row">
            {c.missing.length > 0
              ? <button className="oo-b oo-go" data-b3="make-missing" disabled={going || !!waiting} onClick={() => generate(c.missing, c.order.note, c.order.formats, c.order.base)}>Make the missing</button>
              : <button className="oo-b oo-st" data-b3="resume-plan" disabled={going} onClick={() => sendPlanCheck(plan, resumePrompt).then(() => setSaid("Resume sent"), (e) => setBad(errText(e)))}>Resume the plan</button>}
            {waitingFiles.length > 0 && (
              <button className="oo-b oo-go2" data-b3="approve-final" disabled={approving || !pending.length}
                onClick={() => Promise.all(pending.map((a) => sendApproveGenerated(plan, a))).then(() => (setC(null), setTicked([]), setSaid("Approval sent")), (e) => setBad(errText(e)))}>
                {approving ? "Approving" : `Approve final (${pending.reduce((n, a) => n + a.keep.length, 0)} of ${waitingFiles.length})`}</button>
            )}
          </div>
        </Part>
      )}
      <Part id="generated" head="Approved files" band="info" extra={v ? `${files.length} for v${v.n}` : undefined}>
        {files.length === 0 && <p className="b3-note">None for this version</p>}
        <ul className="b3-list">
          {files.map((f) => <li key={f.file}><b>{kindName(f.kind)}</b> <button className="oo-b oo-st" onClick={() => openFile(f.file, plan.cwd)} title={f.file}>{f.file.split("/").pop()}</button> <span className="b3-note">{dt(f.at)}</span></li>)}
        </ul>
      </Part>
    </>
  );
}

// ---- Harness: the owner's tick on each item of the current version
export function HarnessTab({ plan, v }: { plan: Plan; v: PlanVersion }) {
  const ticks = useHarness(plan.id);
  const [bad, setBad] = useState("");
  const list = v.harness ?? [];
  const { done, all } = harnessCount(list, ticks);
  const current = v.n === plan.current;
  return (
    <Part id="harness" head="Harness" band={all && done === all ? "go" : "hold"} extra={all ? `${done} of ${all} approved` : "none yet"}>
      {all === 0 && <p className="b3-note">No harness yet</p>}
      <ul className="b3-list b3-ticks">
        {list.map((h) => {
          const ok = approved(h, ticks);
          return (
            <li key={h.id}>
              <label className="b3-lab"><input type="checkbox" data-b3="harness-tick" checked={ok} disabled={!current || ticks === null}
                onChange={(e) => tickHarness(plan.id, h, e.target.checked, v.n).catch((x) => setBad(errText(x)))} />{" "}
                <b>{h.id}</b> <span className="b3-chip">{h.kind}</span> <Md line text={h.item} />
                {!ok && phaseOf(plan) !== "explore" && <span className="b3-need"> · not approved: out of Build</span>}</label>
            </li>
          );
        })}
      </ul>
      <Note text={bad} bad />
    </Part>
  );
}

// ---- Ledger: the slots, rounds and spec lines, each press the bridge's ledger command (LedgerView.tsx)
export function LedgerTab({ plan, v }: { plan: Plan; v?: PlanVersion }) {
  const led = useLedger(plan.id);
  const features = (v?.parts?.board?.product ?? []).map((f) => f.feature);
  const [sent, setSent] = useState<{ id: string; key: string; at: string } | null>(null);
  const [bad, setBad] = useState(""), [resumed, setResumed] = useState("");
  const cmd = useCommand(sent?.id ?? "");
  useEffect(() => {
    if (!sent) return;
    if (cmd?.status === "failed") { setBad(`Refused: ${cmd.error ?? "no reason given"}`); setSent(null); }
    else if (led && (led.updatedAt ?? "") !== sent.at) setSent(null);
  }, [cmd, led, sent]);
  useEffect(() => { if (resumed && led && (led.updatedAt ?? "") !== resumed) setResumed(""); }, [led, resumed]);
  if (led === undefined) return <p className="b3-note" aria-busy="true">Reading the ledger</p>;
  if (led === null) return <Part id="ledger" head="Ledger" band="hold" extra="none"><p className="b3-note">This plan has no ledger: nothing of it locks Build</p></Part>;
  const press = (op: LedgerOp, on: { slot?: string; feature?: string }) => {
    setBad("");
    const key = `${op}:${on.slot ?? ""}:${on.feature ?? ""}`;
    setSent({ id: "", key, at: led.updatedAt ?? "" });
    sendLedger(plan, op, on, OP_NAME[op]).then((id) => setSent((s) => (s && s.key === key ? { ...s, id } : s)), (e) => (setSent(null), setBad(errText(e))));
  };
  const busy = !!sent;
  const c = counts(led), locks = buildLocked(led, features), specs = featureRows(led, features), next = resumeLedger(led, features);
  const names = new Map(led.slots.map((s) => [s.id, s.name]));
  return (
    <>
      <Part id="ledger-lock" head={locks.length ? "Build is locked" : "Build is free"} band={locks.length ? "bad" : "go"}>
        <Tiles list={[[c.open, "open"], [c.answered, "answered"], [c.assumed, "to tick"], [c.ticked, "ticked"], [c.waived, "waived"]]} />
        {locks.length > 0 && <ul className="b3-list">{locks.map((l) => <li key={l}>{l}</li>)}</ul>}
        <div className="b3-row">
          <button className="oo-b oo-go" data-b3="ledger-resume" disabled={!next.todo.length || !plan.sessionId || !!resumed}
            onClick={() => { setResumed(led.updatedAt || "sent"); sendPlanMessage(plan, "action", next.text).catch((e) => (setResumed(""), setBad(errText(e)))); }}>Resume ledger</button>
          <span className="b3-note">{resumed ? "Sent to the plan's session" : next.todo.length ? `The session will ${next.todo.join("; ")}` : "Nothing for the session to do"}</span>
        </div>
        {next.owner.length > 0 && <p className="b3-need">Waits for you: {next.owner.join("; ")}</p>}
      </Part>
      <Part id="ledger-slots" head="Slots" extra={`${led.slots.length}`}>
        <ul className="b3-list">
          {led.slots.map((s) => {
            const r = slotRow(s);
            return (
              <li key={s.id} data-slot={s.id}>
                <b>{s.name}</b> <span className={"b3-chip" + (closed(s) ? "" : " b3-need")}>{r.state}</span>{r.closedBy && <span className="b3-note"> closed by {r.closedBy}</span>}
                <div className="b3-note">{s.asks}</div>
                {r.words && <div>{r.whose === "owner" ? "Your words: " : "The session assumes: "}“{r.words}”</div>}
                <div className="b3-row">
                  {slotOps(s).map((op) => op === "waive"
                    ? <button key={op} className="oo-b oo-st" data-b3="ledger-waive" disabled={busy} onClick={() => press(op, { slot: s.id })}>Waive</button>
                    : op === "tick" ? <button key={op} className="oo-b oo-go" data-b3="ledger-tick" disabled={busy} onClick={() => press(op, { slot: s.id })}>Tick: agree</button>
                    : <Armed key={op} className="oo-b oo-st" label="Ask again" again="Press again: empty it, ask again" data="ledger-reopen" disabled={busy} onGo={() => press(op, { slot: s.id })} />)}
                  {sent && sent.key.endsWith(`:${s.id}:`) && <span className="b3-note">Sent</span>}
                </div>
              </li>
            );
          })}
        </ul>
      </Part>
      <Part id="ledger-rounds" head="Rounds" band="hold" extra={`${led.rounds.length}`}>
        <ul className="b3-list">{[...led.rounds].reverse().map((r) => <li key={r.n}><b>Round {r.n}</b> {roundLine(r)} <span className="b3-note">asked {r.asked.map((a) => names.get(a) ?? a).join(", ")} · {dt(r.at)}</span></li>)}</ul>
      </Part>
      <Part id="ledger-specs" head="Spec lines" band="info" extra={`${specs.filter((f) => f.approved).length} of ${specs.length} approved`}>
        <ul className="b3-list">
          {specs.map((f) => (
            <li key={f.feature} data-feature={f.feature}>
              <b>{f.feature}</b> <span className="b3-chip">{f.approved ? "approved" : f.line ? "waits for you" : "no spec line yet"}</span>
              {f.line && <Md text={f.line} />}
              {f.line && !f.approved && <button className="oo-b oo-go" data-b3="ledger-approve" disabled={busy} onClick={() => press("approve_spec", { feature: f.feature })}>Approve</button>}
            </li>
          ))}
        </ul>
      </Part>
      <Note text={bad} bad />
    </>
  );
}

// ---- Message: the plan message box with its 6 kinds, and the messages on the plan, newest first
const HINT: Record<PlanKind, string> = {
  qa: "Ask about the plan. Nothing changes", goal: "The new goal. A new plan version", step: "A step, more work or more tests. A new plan version",
  rule: "Add, edit or remove a rule. A new plan version", lesson: "Which lesson to check, and what you doubt", action: "The work to do. No plan version",
};
export function MessageTab({ plan, runs }: { plan: Plan; runs: Run[] }) {
  const [kind, setKind] = useState<PlanKind>("qa");
  const [text, setText] = useDraft(`b3.msg.${plan.id}`);
  const [beside, setBeside] = useState(true), [busy, setBusy] = useState(false), [said, setSaid] = useState(""), [bad, setBad] = useState("");
  const [count, setCount] = useState(PAGE), [reply, setReply] = useState("");
  const [w, setW] = useState<RunWith>({}); // the run-with pick, as the Plans page's PlanMessage
  const name = Object.fromEntries(PLAN_KINDS) as Record<PlanKind, string>;
  const send = () => {
    if (!text.trim()) return setBad("Write a message first");
    setBusy(true); setBad("");
    sendPlanMessage(plan, kind, text.trim(), undefined, w, beside).then(() => (setText(""), setBusy(false), setSaid(`${name[kind]} sent`)), (e) => (setBusy(false), setBad(errText(e))));
  };
  const msgs = runs.filter((r) => r.planId === plan.id && r.action === "message" && !r.stepId && !r.answerStep).sort((a, b) => (b.createdAt ?? "").localeCompare(a.createdAt ?? ""));
  return (
    <>
      <Part id="message" head="Send a message" band="go">
        <div className="b3-row" role="radiogroup" aria-label="Kind">
          {PLAN_KINDS.map(([k, n]) => <button key={k} role="radio" aria-checked={kind === k} className={kind === k ? "oo-b oo-go" : "oo-b oo-st"} data-b3={"kind-" + k} onClick={() => setKind(k)}>{n}</button>)}
        </div>
        <Grow label="Message on this plan" value={text} onChange={(x) => (setText(x), setBad(""))} placeholder={HINT[kind]} rows={3} />
        <div className="b3-row">
          {BESIDE_KINDS.includes(kind) && <label className="b3-lab" title="While a step runs: its own session; waits only if it touches a running step's work or files"><input type="checkbox" checked={beside} onChange={(e) => setBeside(e.target.checked)} /> Run beside the steps</label>}
          <span className="b3-with" data-b3-with="message"><RunWithPicker box={plan.machine} value={w} onChange={setW} fresh session={plan.sessionId} /></span>
          <button className="oo-b oo-go" data-b3="send-message" disabled={busy} onClick={send}>Send as {name[kind]}</button>
          <Note text={said} /> <Note text={bad} bad />
        </div>
      </Part>
      <Part id="messages" head="Messages on this plan" band="info" extra={`${msgs.length}`}>
        {msgs.length === 0 && <p className="b3-note">None yet</p>}
        <ul className="b3-list">
          {msgs.slice(0, count).map((r) => (
            <li key={r.id}>
              <b>{r.kind ? name[r.kind as PlanKind] ?? r.kind : "Message"}</b> <span className="b3-note">{dt(r.createdAt)} · {r.status}</span>
              <Md text={r.ownerText ?? r.prompt ?? ""} cwd={plan.cwd} />
              {(r.status === "done" || r.status === "lost") && <button className="oo-b oo-st" data-b3="reply" onClick={() => setReply(reply === r.id ? "" : r.id)}>{reply === r.id ? "Hide reply" : "Reply"}</button>}
              {reply === r.id && <PcText run={r.id} cwd={plan.cwd} />}
            </li>
          ))}
        </ul>
        <More shown={count} all={msgs.length} onMore={() => setCount(count + PAGE)} />
      </Part>
    </>
  );
}

// ---- Versions: newest first, each with its change; Choose this branch; its text on demand
export function VersionsTab({ plan, versions }: { plan: Plan; versions: PlanVersion[] }) {
  const [count, setCount] = useState(PAGE), [open, setOpen] = useState<number | null>(null), [bad, setBad] = useState(""), [said, setSaid] = useState("");
  const list = [...versions].sort((a, b) => b.n - a.n);
  const chosen = plan.chosen ?? plan.current;
  return (
    <Part id="versions" head="Versions" band="info" extra={`v${plan.current} current · ${list.length}`}>
      <ul className="b3-list">
        {list.slice(0, count).map((v) => (
          <li key={v.n} data-b3-version={v.n}>
            <b>v{v.n}</b> <span className={"oo-ph " + phaseOf(v)}>{phaseName(phaseOf(v))}</span> <span className="b3-note">{dt(v.createdAt)}{v.n === plan.current ? " · current" : ""}{v.n === chosen ? " · chosen" : ""}</span>
            <div>{v.change ? <><b>{v.change.kind === "board" ? "Update board" : PLAN_KINDS.find(([k]) => k === v.change!.kind)?.[1] ?? v.change.kind}</b>: {v.change.message}</> : v.note || "no note"}</div>
            <div className="b3-row">
              <button className="oo-b oo-st" data-b3="version-text" onClick={() => setOpen(open === v.n ? null : v.n)}>{open === v.n ? "Hide text" : "Text"}</button>
              {v.n !== chosen && <button className="oo-b oo-st" data-b3="choose-branch" onClick={() => chooseVersion(plan.id, v.n).then(() => setSaid(`v${v.n} chosen`), (e) => setBad(errText(e)))}>Choose this branch</button>}
            </div>
            {open === v.n && (v.slim ? <p className="b3-note" aria-busy="true">Reading v{v.n}</p> : <Md text={v.text} cwd={plan.cwd} />)}
          </li>
        ))}
      </ul>
      <More shown={count} all={list.length} onMore={() => setCount(count + PAGE)} />
      <p><Note text={said} /> <Note text={bad} bad /></p>
    </Part>
  );
}

// ---- Decisions: every question of the plan, newest first, with the pick, the note and the version it made
export function DecisionsTab({ plan, versions, items }: { plan: Plan; versions: PlanVersion[]; items: InboxItem[] }) {
  const nav = useOfficeNav();
  const [count, setCount] = useState(PAGE);
  const qs = items.filter((q) => q.planId === plan.id && (q.kind === "question" || q.kind === "suggestion" || q.kind === "result")).sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  const answered = qs.filter((q) => q.answer).length;
  const slim = versions.some((x) => x.slim);
  const madeIn = (q: InboxItem) => versions.find((v) => v.madeBy?.some((d) => d.id === q.id || (d.title === q.title && d.choice === q.answer?.choice)))?.n;
  return (
    <Part id="decisions" head="Decisions" band="go" extra={`${answered} decided · ${qs.length - answered} waiting`}>
      {qs.length === 0 && <p className="b3-note">No question on this plan yet</p>}
      <ul className="b3-list">
        {qs.slice(0, count).map((q) => {
          const made = q.answer && !slim ? madeIn(q) : undefined;
          return (
            <li key={q.id} data-b3-decision={q.id}>
              <b>{q.title}</b> → {q.answer ? <b>{q.answer.choice || "your own answer"}</b> : <span className="b3-need">waiting for you</span>}
              <span className="b3-note"> · {q.kind}{q.round ? ` · round v${q.round}` : ""}{made ? ` · made v${made}` : ""}{q.answer ? ` · ${dt(q.answer.at)}` : ""}</span>
              {q.answer?.text && <div>Your note: <Md line text={q.answer.text} /></div>}
              {nav && <button className="oo-b oo-st" data-b3="open-decision" onClick={() => nav.openItem(q.id)}>Open</button>}
            </li>
          );
        })}
      </ul>
      <More shown={count} all={qs.length} onMore={() => setCount(count + PAGE)} />
    </Part>
  );
}
