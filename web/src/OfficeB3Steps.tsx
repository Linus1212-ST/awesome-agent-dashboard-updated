// G9 (builder 3): the plan's steps in the Office (the owner, 2026-12-30, G9 "A. Build in the Office", "B. Office-made
// controls per gap"). The Steps bar of the Plans page (PlanParts.tsx StepBar): run next, run all, stop, rerun failed, run
// selected with step ticks, max at once, Auto-tick; then every step with its state, and on one step: its card, its picks
// (PicksTable), its check (StepCheckBox: edit, tick, run), "I checked it" (Receipt.tsx OwnerReceipt), its evidence
// (EvidenceView.tsx), its claims (ClaimChip.tsx Release) and its run's result with Continue from, Run again, Go back
// (StepResults.tsx RunCard), Fork (Forks.tsx), Put in folder (StepResults.tsx PutBox). Same orders, same helpers.
import { useEffect, useState } from "react";
import { askEvidence, checkTicked, runCheck, runAllSteps, runSelected, runStep, saveCheckCommand, sendFork, sendMove, sendOwnerReceipt, sendPut,
  setAutoTick, setMaxTogether, setStepPick, stopChain, tickCheck, useClaims, useCommand, useHarness, usePlanChain, usePlanCopies, usePlanPicks,
  usePlanPuts, usePlanResults, usePlanSteps, useRunPrefs, useStepChecks, useStepEvidence,
  type Claim, type InboxItem, type Plan, type PlanCopy, type PlanPicks, type PlanPut, type PlanResult, type PlanStep, type PlanVersion, type Run, type StepCheck, type StepPick } from "./data";
import { pickOf } from "./PlanParts";
import { buildNote } from "./harness";
import { needsLabel, needsOf, optionalOf, optionalState, selectedState, type OwnNeeds } from "./needs";
import { phaseName, phaseOf } from "./phases";
import { endedChain } from "./planNext";
import { liveResult } from "./cardLive";
import { announce } from "./announce";
import { releaseClaim } from "./ClaimChip";
import { REPORTED, fileKey, nextSteps } from "./StepResults";
import { continueOn, places, useBoxesUp } from "./sends";
import { GOAL_LIMIT } from "./Forks";
import { LocalImg } from "./FileView";
import { Md } from "./Markdown";
import { dt } from "./fmt";
import { useDraft } from "./OfficeOrch";
import { useOfficeNav } from "./OfficePane";
import { Armed, Grow, Note, Part, Tiles, errText } from "./OfficeB3Bits";

type Row = NonNullable<PlanVersion["parts"]>["steps"][number];
const LIVE = new Set(["new", "running"]);
const PAGE = 10;

export function StepsTab({ plan, v, runs, items, goPhase }: { plan: Plan; v: PlanVersion; runs: Run[]; items: InboxItem[]; goPhase: () => void }) {
  const rows = v.parts?.steps ?? [];
  const stepRows = usePlanSteps(plan.id), picks = usePlanPicks(plan.id), chain = usePlanChain(plan.id), ticks = useHarness(plan.id), prefs = useRunPrefs();
  const [ticked, setTicked] = useState<string[]>([]), [open, setOpen] = useState(""), [count, setCount] = useState(PAGE);
  const [note, setNote] = useState(""), [bad, setBad] = useState(""), [starting, setStarting] = useState("");
  const fail = (e: unknown) => setBad(errText(e));
  const sv = (id: string) => stepRows?.find((s) => s.stepId === id);
  const st = (id: string) => sv(id)?.state as string | undefined;
  const harness = buildNote(v.harness, ticks);
  const needs = needsOf(rows, picks?.steps);
  const ph = phaseOf(plan), runsOn = ph === "build" || ph === "verify" || ph === "optimize";
  const going = runs.filter((r) => r.stepId && LIVE.has(r.status));
  useEffect(() => { if (starting && going.some((r) => r.stepId === starting)) setStarting(""); }, [starting, going.length]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (!starting) return; const t = setTimeout(() => setStarting(""), 15000); return () => clearTimeout(t); }, [starting]);
  const done = rows.filter((r) => st(r.id) === "done"), failed = rows.filter((r) => st(r.id) === "failed"), checking = rows.filter((r) => st(r.id) === "checking");
  const left = rows.length - done.length;
  const next = rows.find((r) => !["done", "checking", "failed"].includes(st(r.id) ?? "") && !going.some((g) => g.stepId === r.id));
  const on = chain?.state === "on";
  const ended = chain ? endedChain(chain, left) : null;
  // Run selected, as the Plans page: a done step or one waiting for its receipt is not ticked (a rerun is the step's Run)
  const free = rows.filter((r) => st(r.id) !== "done" && st(r.id) !== "checking");
  const chosen = ticked.filter((x) => free.some((r) => r.id === x));
  const opt = optionalOf(rows, picks?.steps);
  const sel = selectedState(rows, needs, chosen, st, opt);
  const canRun = chosen.filter((x) => sel[x].can);
  const max = picks?.maxTogether ?? 2;
  const run = (r: Row) => {
    setStarting(r.id); setBad("");
    runStep(plan, r, harness, pickOf(picks, r.id, prefs, plan.machine), needs[r.id]).then(() => (announce(`Step ${r.id} started`), setNote(`${r.id} sent`)), (e) => { setStarting(""); fail(e); });
  };
  if (!stepRows) return <p className="b3-note" aria-busy="true">Reading the steps</p>;
  return (
    <>
      <Part id="steps-bar" head="Run" band={runsOn ? "go" : "hold"} extra={chain && (on || ended) ? (on ? `running ${Object.keys(chain.running ?? {}).join(", ") || chain.stepId || ""}${chain.left ? ` · ${chain.left} left` : ""}` : ended!.text) : undefined}>
        <Tiles list={[[`${done.length} of ${rows.length}`, "done"], [failed.length, "failed"], [checking.length, "checking"], [going.length, "running"]]} />
        {!runsOn ? (
          <div className="b3-row"><span className="b3-note">Runs are off in {phaseName(ph)}</span><button className="oo-b oo-st" data-b3="to-phase" onClick={goPhase}>Move the phase</button></div>
        ) : (
          <div className="b3-row" role="toolbar" aria-label="Run the steps">
            {next && !on && <button className="oo-b oo-go" data-b3="run-next" disabled={starting === next.id} onClick={() => run(next)}>{starting === next.id ? `Starting ${next.id}` : `Run ${next.id}`}</button>}
            {on ? <Armed label={chain?.only ? "Stop run selected" : "Stop run all"} data="stop-chain" onGo={() => stopChain(plan.id).then(() => setNote("Stop sent"), fail)} />
              : <button className="oo-b oo-go2" data-b3="run-all" disabled={!left} onClick={() => runAllSteps(plan).then(() => (announce("Run all sent"), setNote("Run all sent")), fail)}>Run all ({left})</button>}
            {failed.length > 0 && !on && <button className="oo-b oo-st" data-b3="rerun-failed" title={failed.map((r) => r.id).join(", ")}
              onClick={() => runSelected(plan, failed.map((r) => r.id)).then(() => setNote("Rerun sent"), fail)}>Rerun {failed.length} failed</button>}
            <button className="oo-b oo-go" data-b3="run-selected" disabled={!chosen.length || canRun.length < chosen.length || on}
              title="Each ticked step runs in its own fresh session, up to max at once"
              onClick={() => runSelected(plan, rows.map((r) => r.id).filter((x) => chosen.includes(x))).then(() => (setTicked([]), setNote("Run selected sent")), fail)}>Run selected ({chosen.length})</button>
            <label className="b3-lab" title="How many steps may run at once, in Run selected and for steps ticked Together">Max at once{" "}
              <select value={max} data-b3="max" aria-label="max at once" onChange={(e) => setMaxTogether(plan.id, Number(e.target.value)).then(() => setNote(`Max ${e.target.value}`), fail)}>
                {[1, 2, 3, 4].map((k) => <option key={k} value={k}>{k}</option>)}
              </select>
            </label>
            <label className="b3-lab" title="On: on a done report the bridge runs the proposed check once; a pass ticks it, a fail goes back to the session">
              <input type="checkbox" data-b3="auto-tick" checked={picks?.autoTick !== false} onChange={(e) => setAutoTick(plan.id, e.target.checked).then(() => setNote(e.target.checked ? "Auto-tick on" : "Auto-tick off"), fail)} /> Auto-tick
            </label>
          </div>
        )}
        {chosen.length > canRun.length && <p className="b3-bad">{chosen.filter((x) => !sel[x].can).map((x) => `${x} needs ${sel[x].miss.join(", ")}`).join(" · ")}</p>}
        <p><Note text={note} /> <Note text={bad} bad /></p>
      </Part>
      <Part id="steps-list" head="Steps" extra={`${rows.length}`}>
        <ul className="b3-steps">
          {rows.slice(0, count).map((r) => {
            const s = st(r.id) ?? "next", isFree = free.some((x) => x.id === r.id), live = going.some((g) => g.stepId === r.id);
            const qs = items.filter((i) => i.stepId === r.id && i.status === "open").length;
            return (
              <li key={r.id} data-b3-step={r.id} className={open === r.id ? "on" : ""}>
                <div className="b3-steprow">
                  {runsOn && <input type="checkbox" aria-label={`select ${r.id}`} disabled={!isFree} checked={chosen.includes(r.id)} data-b3="tick-step"
                    onChange={(e) => setTicked(e.target.checked ? [...chosen, r.id] : chosen.filter((x) => x !== r.id))} />}
                  <span className={"b3-state " + (live ? "now" : s)}>{live ? "running" : s}</span>
                  <b className="b3-grow">{r.id} · {r.title}{qs ? <span className="b3-need"> · {qs} waiting</span> : null}</b>
                  {runsOn && <button className="oo-b oo-go" data-b3="run-step" disabled={live || starting === r.id} onClick={() => run(r)}>{live ? "Running" : starting === r.id ? "Starting" : s === "done" ? "Run again" : "Run"}</button>}
                  <button className="oo-b oo-st" data-b3="open-step" aria-expanded={open === r.id} onClick={() => setOpen(open === r.id ? "" : r.id)}>{open === r.id ? "Close" : "Open"}</button>
                </div>
                <p className="b3-note">needs {needsLabel(needs[r.id])}{optionalState(r, picks?.steps) === "yes" ? " · optional" : ""}{isFree && chosen.includes(r.id) ? (sel[r.id].wait.length ? ` · starts after ${sel[r.id].wait.join(", ")}` : sel[r.id].can ? " · starts now" : "") : ""}</p>
                {open === r.id && <StepDetail plan={plan} v={v} r={r} rows={rows} sv={sv(r.id)} picks={picks} needs={needs} runsOn={runsOn} />}
              </li>
            );
          })}
        </ul>
        {rows.length > count && <button className="oo-b oo-st" data-b3="more-steps" onClick={() => setCount(count + PAGE)}>Show {Math.min(PAGE, rows.length - count)} more of {rows.length - count}</button>}
      </Part>
    </>
  );
}

function StepDetail({ plan, v, r, rows, sv, picks, needs, runsOn }: { plan: Plan; v: PlanVersion; r: Row; rows: Row[]; sv?: PlanStep; picks: PlanPicks | null;
  needs: Record<string, string[] | null>; runsOn: boolean }) {
  const card = v.parts?.board?.stepCards?.find((x) => x.step === r.id);
  const res = liveResult(card, sv);
  const checks = useStepChecks(plan.id), claims = useClaims(plan.id), evidence = useStepEvidence(plan.id);
  const results = usePlanResults(plan.id).filter((x) => x.stepId === r.id);
  const copies = usePlanCopies(plan.id), puts = usePlanPuts(results.length ? plan.id : undefined);
  const c = checks.find((x) => x.stepId === r.id);
  const shownId = sv?.resultId ?? results[results.length - 1]?.id ?? "";
  const [pick, setPick] = useState("");
  const result = results.find((x) => x.id === (pick || shownId)) ?? results[results.length - 1];
  const mine = claims.filter((x) => x.kind === "step" && x.stepId === r.id);
  return (
    <div className="b3-detail" data-b3-detail={r.id}>
      <Part id="card" head="Card" band="info">
        <dl className="b3-card">
          <dt>For</dt><dd>{card?.for || "not written yet"}</dd>
          <dt>How</dt><dd>{card?.how || "not written yet"}</dd>
          <dt>Done</dt><dd>{res.done}</dd>
          <dt>Missed</dt><dd className={res.missed === "nothing" ? "" : "b3-need"}>{res.missed}</dd>
        </dl>
        <details className="b3-fold"><summary>Step text and check</summary><Md text={`${r.does}\n\n**Check:** ${r.check}`} cwd={plan.cwd} /></details>
        {sv && <p className="b3-note">{sv.versions.length} replies · newest {sv.versions.length ? dt(sv.versions[sv.versions.length - 1].at) : "none"}</p>}
      </Part>
      {runsOn && <Picks plan={plan} r={r} rows={rows} picks={picks} needs={needs} />}
      <CheckPart plan={plan} id={r.id} c={c} done={sv?.state === "done" || sv?.state === "failed" || sv?.state === "checking"} />
      <ReceiptPart plan={plan} sv={sv} />
      <EvidencePart plan={plan} id={r.id} e={evidence.find((x) => x.stepId === r.id)} />
      {mine.length > 0 && <Part id="claims" head="Claims" band="hold" extra={`${mine.length}`}>{mine.map((x) => <ClaimRow key={x.key} c={x} />)}</Part>}
      <Part id="result" head="Result" band="go" extra={result ? `run ${result.run} · ${result.state || "started"}` : "no run yet"}>
        {results.length > 1 && (
          <label className="b3-lab">Run{" "}
            <select value={result?.id ?? ""} aria-label="which run" onChange={(e) => setPick(e.target.value)}>
              {[...results].reverse().map((x) => <option key={x.id} value={x.id}>run {x.run} · {x.state || "started"}{x.id === shownId ? " · shown" : ""}</option>)}
            </select>
          </label>
        )}
        {result ? <ResultBox plan={plan} r={result} rows={rows} needs={needs} all={results} copy={copies.find((x) => x.id === result.id)} puts={puts} />
          : <p className="b3-note">No run of this step yet</p>}
      </Part>
    </div>
  );
}

// Per-step picks (PlanParts.tsx PicksTable): a change saves the step's whole row as shown
function Picks({ plan, r, rows, picks, needs }: { plan: Plan; r: Row; rows: Row[]; picks: PlanPicks | null; needs: Record<string, string[] | null> }) {
  const prefs = useRunPrefs();
  const [bad, setBad] = useState(""), [note, setNote] = useState("");
  const w = pickOf(picks, r.id, prefs, plan.machine);
  const set = (change: Partial<StepPick>, said: string) => setStepPick(plan.id, r.id, { ...w, ...change }).then(() => setNote(said), (e) => setBad(errText(e)));
  const own: OwnNeeds = w.needs;
  const kind = Array.isArray(own) ? (own.length ? "list" : "none") : own === "earlier" ? "earlier" : "session";
  const now = needs[r.id];
  const os = optionalState(r, picks?.steps);
  return (
    <Part id="picks" head="Picks" extra={picks?.steps?.[r.id] ? "set" : "not set"}>
      <div className="b3-row">
        <label className="b3-lab">Handoff{" "}
          <select value={w.fresh} data-b3="pick-handoff" aria-label={`${r.id} handoff`} onChange={(e) => set({ fresh: e.target.value as StepPick["fresh"] }, "Handoff saved")}>
            <option value="auto">auto</option><option value="always">fresh with a handoff</option><option value="never">resume as is</option>
          </select>
        </label>
        <label className="b3-lab" title="May run beside other ticked steps, each in its own fresh session"><input type="checkbox" data-b3="pick-together" checked={w.together} onChange={(e) => set({ together: e.target.checked }, "Together saved")} /> Together</label>
        <label className="b3-lab" title="Blender, Unreal, GPU: runs alone"><input type="checkbox" data-b3="pick-heavy" checked={w.heavy} onChange={(e) => set({ heavy: e.target.checked }, "Heavy saved")} /> Heavy</label>
        <label className={"b3-lab" + (os === "proposed" ? " b3-need" : "")} title="An optional step is never waited for and its fail holds no step">
          <input type="checkbox" data-b3="pick-optional" checked={os === "yes"} onChange={(e) => set({ optional: e.target.checked }, "Optional saved")} /> Optional{os === "proposed" ? " (proposed)" : ""}</label>
      </div>
      <div className="b3-row" role="radiogroup" aria-label={`${r.id} needs`}>
        <span className="b3-lab">Needs {needsLabel(now)}</span>
        {([["session", "session's", null], ["earlier", "all earlier", "earlier"], ["none", "none", []]] as [string, string, OwnNeeds][]).map(([k, l, n]) => (
          <label key={k} className="b3-lab"><input type="radio" name={`b3needs.${r.id}`} data-b3={"needs-" + k} checked={kind === k} onChange={() => set({ needs: n }, "Needs saved")} /> {l}</label>
        ))}
        {rows.filter((x) => x.id !== r.id).map((x) => (
          <label key={x.id} className="b3-lab" title={x.title}><input type="checkbox" aria-label={`${r.id} needs ${x.id}`} checked={!!now?.includes(x.id)}
            onChange={(e) => set({ needs: e.target.checked ? [...(now ?? []), x.id] : (now ?? []).filter((y) => y !== x.id) }, "Needs saved")} /> {x.id}</label>
        ))}
      </div>
      <p><Note text={note} /> <Note text={bad} bad /></p>
    </Part>
  );
}

// the step's check (PlanParts.tsx StepCheckBox): the session proposes, the owner edits and ticks; the bridge runs a ticked one
function CheckPart({ plan, id, c, done }: { plan: Plan; id: string; c?: StepCheck; done: boolean }) {
  const [draft, setDraft] = useDraft(`b3.check.${plan.id}.${id}`);
  const text = draft || c?.command || "";
  const changed = !!draft && draft.trim() !== (c?.command ?? "").trim();
  const ok = checkTicked(c), going = c?.state === "queued" || c?.state === "running";
  const [busy, setBusy] = useState(false), [bad, setBad] = useState(""), [note, setNote] = useState("");
  const act = (f: () => Promise<unknown>, said: string) => { setBusy(true); setBad(""); f().then(() => (setBusy(false), setNote(said)), (e) => (setBusy(false), setBad(errText(e)))); };
  const r = c?.last;
  return (
    <Part id="check" head="Check" band={r ? (r.exit === 0 ? "go" : "bad") : undefined} extra={r ? (r.timedOut ? "stopped at 10 min" : `exit ${r.exit}`) : ok ? "ticked" : c?.command ? "not ticked" : "none"}>
      <Grow label={`${id} check command`} value={text} onChange={(x) => setDraft(x.replace(/\n/g, " "))} placeholder="none yet: the session proposes one, or type it" rows={1} />
      <div className="b3-row">
        {changed && <button className="oo-b oo-go" data-b3="check-save" disabled={busy || !draft.trim()} onClick={() => act(() => saveCheckCommand(plan.id, id, draft).then(() => setDraft("")), "Check saved")}>Save</button>}
        {c?.command && !changed && (
          <label className="b3-lab"><input type="checkbox" data-b3="check-tick" checked={ok} disabled={busy} onChange={(e) => act(() => tickCheck(c, e.target.checked), e.target.checked ? "Ticked" : "Unticked")} /> {ok ? "Ticked: the bridge runs it" : "Tick to let the bridge run it"}</label>
        )}
        {c && ok && !changed && <button className="oo-b oo-go" data-b3="check-run" disabled={busy || going} onClick={() => act(() => runCheck(plan, c), "Check sent")}>{c.state === "running" ? "Running" : c.state === "queued" ? "Queued" : "Run check"}</button>}
        <Note text={note} /> <Note text={bad} bad />
      </div>
      {done && c?.command && !ok && !r && <p className="b3-note">Not ticked: not run on the done report</p>}
      {r && (<>
        <p className="b3-note">{r.seconds} s · on {r.trigger === "done" ? "the done report" : "Run check"} · {dt(r.endedAt)}</p>
        <pre className="b3-out">{r.tail || "(no output)"}</pre>
      </>)}
    </Part>
  );
}

// "I checked it" (Receipt.tsx OwnerReceipt): on a step the session reported that waits for its receipt or failed; the note
// typed here is the receipt (the backoffice asks it in a prompt box)
function ReceiptPart({ plan, sv }: { plan: Plan; sv?: PlanStep }) {
  const key = `b3.receipt.${plan.id}.${sv?.stepId ?? ""}`;
  const [text, setText] = useDraft(key);
  const [said, setSaid] = useState(""), [bad, setBad] = useState("");
  const reported = (sv?.versions ?? []).some((v) => v.state === "checking" || v.state === "done" || !!v.receiptBy);
  const can = !!sv && reported && (sv.state === "checking" || sv.state === "failed");
  const last = [...(sv?.versions ?? [])].reverse().find((v) => v.state === "done")?.receipt;
  return (
    <Part id="receipt" head="Receipt" band={sv?.state === "done" ? "go" : can ? "bad" : "hold"}
      extra={sv?.state === "checking" ? "waiting for receipt" : sv?.state === "done" ? (last ? `${last.kind} · ${dt(last.at)}` : "no receipt") : sv?.state ?? "next"}>
      {can ? (<>
        <Grow label="What did you check" value={text} onChange={setText} placeholder="What did you check? (kept as the receipt)" />
        <div className="b3-row">
          <button className="oo-b oo-go" data-b3="i-checked" disabled={!!said} title="You checked it yourself: your word is the receipt and the step turns done"
            onClick={() => sendOwnerReceipt(plan, sv!.stepId, text).then(() => (setText(""), setSaid("Sent, the bridge marks it done")), (e) => setBad(errText(e)))}>I checked it</button>
          <Note text={said} /> <Note text={bad} bad />
        </div>
      </>) : <button className="oo-b oo-st" data-b3="i-checked" disabled title="Shown when the step waits for its receipt or failed">I checked it</button>}
    </Part>
  );
}

function EvidencePart({ plan, id, e }: { plan: Plan; id: string; e?: ReturnType<typeof useStepEvidence>[number] }) {
  const [bad, setBad] = useState(""), [note, setNote] = useState("");
  const last = e?.sets?.[0];
  const busy = e?.state === "queued" || e?.state === "running";
  const ck = e?.check;
  const go = (what: "pictures" | "check") => askEvidence(plan, id, what).then(() => setNote(what === "pictures" ? "Pictures asked" : "LLM check asked"), (x) => setBad(errText(x)));
  return (
    <Part id="evidence" head="Evidence" band="info" extra={`${last ? last.pictures.length : 0} pictures${ck && last && ck.set === last.at ? ` · LLM ${ck.overall}` : ""}${busy ? " · working" : ""}`}>
      <div className="b3-row">
        <button className="oo-b oo-go" data-b3="evidence-pictures" disabled={busy} onClick={() => go("pictures")}>Generate evidence</button>
        <button className="oo-b oo-st" data-b3="evidence-check" disabled={busy || !last} onClick={() => go("check")}>LLM check</button>
        <Note text={note} /> <Note text={bad} bad />
      </div>
      {e?.error && !busy && <p className="b3-bad">{e.error}</p>}
      {last && (
        <div className="b3-pics">
          {last.pictures.map((p) => {
            const m = ck && ck.set === last.at ? ck.pictures.find((x) => x.path === p) : undefined;
            return <figure key={p}><LocalImg src={p} alt={p.split(/[\\/]/).pop()} cwd={plan.cwd} /><figcaption>{m ? `${m.verdict}: ${m.why}` : p.split(/[\\/]/).pop()}</figcaption></figure>;
          })}
        </div>
      )}
    </Part>
  );
}

function ClaimRow({ c }: { c: Claim }) {
  const [said, setSaid] = useState("");
  return (
    <div className="b3-row" data-b3-claim={c.key}>
      <span className="b3-chip">claimed · {c.machine} · {c.by === "run" ? `run ${c.runId.slice(0, 8)}` : `session ${c.sessionId.slice(0, 8)}`} · {dt(c.at)}</span>
      {said ? <Note text={said} /> : <Armed label="Release" again="Press again: release" data="claim-release" onGo={() => releaseClaim(c).then(() => setSaid("Released"), (e) => setSaid(`Not released: ${errText(e)}`))} />}
    </div>
  );
}

// one run's result and the owner's moves on it (StepResults.tsx RunCard, Forks.tsx ForkBox, PutBox)
function ResultBox({ plan, r, rows, needs, all, copy, puts }: { plan: Plan; r: PlanResult; rows: Row[]; needs: Record<string, string[] | null>; all: PlanResult[];
  copy?: PlanCopy; puts: PlanPut[] }) {
  const [to, setTo] = useState(""), [boxName, setBox] = useState(""), [cmd, setCmd] = useState(""), [bad, setBad] = useState(""), [press, setPress] = useState(false);
  const { boxes, up } = useBoxesUp();
  const c = useCommand(cmd);
  const busy = press || (!!cmd && (!c || c.status === "new" || c.status === "running"));
  const at = places(boxes, up, plan, copy);
  const box = at.find((b) => b.name === boxName) ?? at.find((b) => !b.why) ?? at[0];
  const off = box?.why ?? "";
  const said = REPORTED.includes(r.state) || (r.versions ?? []).some((x) => REPORTED.includes(x.state));
  const next = nextSteps(rows, needs, r.stepId);
  const target = next.includes(to) ? to : next[0] ?? "";
  const go = (kind: "continue" | "again" | "back") => {
    setPress(true); setBad("");
    (kind === "continue" && box ? continueOn(plan, r, target, box, boxes) : sendMove(plan, r, kind, kind === "continue" ? target : ""))
      .then((id) => (setCmd(id), setPress(false)), (e) => (setCmd(""), setPress(false), setBad(errText(e))));
  };
  const from = (r.from ?? []).map((x) => all.find((y) => y.id === x)).filter((x): x is PlanResult => !!x);
  const rep = r.report;
  return (
    <div className="b3-result" data-b3-result={r.id}>
      <p className="b3-note">{r.machine} · {dt(r.startedAt)}{r.minutes != null ? ` · ${r.minutes} min` : ""} · from {from.length ? from.map((x) => `${x.stepId} run ${x.run}`).join(", ") : "the plan's own files"}
        {copy ? (copy.state === "ready" ? ` · its copy: ${copy.files} files` : copy.state === "removed" ? " · its copy was removed" : "") : " · no copy"}</p>
      {rep?.built?.length ? <><b>Built</b><Md text={rep.built.map((x) => `- ${x}`).join("\n")} cwd={plan.cwd} /></> : null}
      {rep?.not_done?.length ? <><b className="b3-need">Not done</b><Md text={rep.not_done.map((x) => `- ${x.item}${x.fix ? ` → ${x.fix}` : ""}`).join("\n")} cwd={plan.cwd} /></> : null}
      {r.reply ? <details className="b3-fold"><summary>Full reply ({r.reply.length.toLocaleString()} chars)</summary><Md text={r.reply} cwd={copy?.cwd ?? plan.cwd} /></details> : <p className="b3-note">No report yet</p>}
      <div className="b3-row">
        <button className="oo-b oo-go" data-b3="continue" disabled={busy || !said || !next.length || !!off} title={off ? `On box ${box!.name}: ${off}` : next.length ? "This run is chosen, and the next step runs from its files" : "No step starts from this one"}
          onClick={() => go("continue")}>Continue from this{next.length === 1 ? ` to ${next[0]}` : ""}</button>
        {next.length > 1 && <select value={target} aria-label="next step" onChange={(e) => setTo(e.target.value)}>{next.map((s) => <option key={s} value={s}>{s}</option>)}</select>}
        {at.length > 0 && <select value={box!.name} aria-label="on which box" onChange={(e) => setBox(e.target.value)}>{at.map((b) => <option key={b.name} value={b.name}>on {b.name}{b.why ? `: ${b.why}` : ""}</option>)}</select>}
        <button className="oo-b oo-st" data-b3="again" disabled={busy} title="One more run of this step, from what this run started from" onClick={() => go("again")}>Run this step again</button>
        <button className="oo-b oo-st" data-b3="back" disabled={busy || !said} title="This run is chosen; the steps after it wait for a run from here. Nothing runs, nothing is deleted" onClick={() => go("back")}>Go back to here</button>
      </div>
      {cmd && <p className="b3-note" data-b3-said="move">{busy ? "Sent" : c?.status === "failed" ? <span className="b3-bad">{c.error}</span> : c?.said ?? "Done"}</p>}
      <Note text={bad} bad />
      <ForkPart plan={plan} r={r} copy={copy} can={said} />
      {copy ? <PutPart plan={plan} r={r} copy={copy} puts={puts} /> : <p className="b3-note">Put in folder: this run has no copy</p>}
    </div>
  );
}

function ForkPart({ plan, r, copy, can }: { plan: Plan; r: PlanResult; copy?: PlanCopy; can: boolean }) {
  const [open, setOpen] = useState(false), [cmd, setCmd] = useState(""), [bad, setBad] = useState("");
  const [goal, setGoal] = useDraft(`b3.fork.${r.id}`);
  const c = useCommand(cmd);
  const busy = !!cmd && (!c || c.status === "new" || c.status === "running");
  const long = goal.trim().length > GOAL_LIMIT;
  const nav = useOfficeNav();
  return (
    <div className="b3-sub" data-b3-fork={r.id}>
      <button className="oo-b oo-st" data-b3="fork" disabled={busy || !can} title="A new plan with your goal, from this run; this plan is not changed" onClick={() => setOpen(!open)}>Fork to a new goal</button>
      {open && (<>
        <Grow label="The fork's goal" value={goal} onChange={setGoal} placeholder="The fork's goal, in your words" rows={2} />
        <p className="b3-note">Opens in Explore · takes {copy?.state === "ready" ? "its own copy of this run's files" : "copies of the files this run's reports name"} · every rule and lesson goes with it</p>
        <div className="b3-row">
          <button className="oo-b oo-go" data-b3="fork-open" disabled={!goal.trim() || long} onClick={() => sendFork(plan, r, goal.trim(), {}).then((id) => (setCmd(id), setOpen(false), setGoal("")), (e) => setBad(errText(e)))}>Open the fork</button>
          <button className="oo-b oo-st" onClick={() => setOpen(false)}>Close</button>
          {long && <span className="b3-bad">{goal.trim().length} of {GOAL_LIMIT} characters</span>}
        </div>
      </>)}
      {cmd && <p className="b3-note" data-b3-said="fork">{busy ? "Opening the fork" : c?.status === "failed" ? <span className="b3-bad">{c.error}</span> : <>{c?.said} {c?.newPlanId && nav && <button className="oo-b oo-st" onClick={() => nav.openPlan(String(c.newPlanId))}>Open it</button>}</>}</p>}
      <Note text={bad} bad />
    </div>
  );
}

// Put in real folder (StepResults.tsx PutBox): the first press lists what would be written, the second writes it; Undo the same way
function PutPart({ plan, r, copy, puts }: { plan: Plan; r: PlanResult; copy: PlanCopy; puts: PlanPut[] }) {
  const [cmd, setCmd] = useState(""), [open, setOpen] = useState(""), [picks, setPicks] = useState<Record<string, "run" | "real">>({}), [bad, setBad] = useState("");
  const c = useCommand(cmd);
  const busy = !!cmd && (!c || c.status === "new" || c.status === "running");
  const done = puts.filter((p) => p.resultId === r.id && p.state === "done" && p.kind === "put");
  const look = puts.find((p) => p.id === open);
  const ask = (undo = "") => { setOpen(undo ? `${undo}_undo` : `${r.id}_look`); setPicks({}); sendPut(plan, r.id, { stage: "look", undo }).then(setCmd, (e) => setBad(errText(e))); };
  const clashes = look?.files.filter((f) => f.clash) ?? [], plain = look?.files.filter((f) => !f.clash) ?? [];
  const left = clashes.filter((f) => !picks[fileKey(f)]).length;
  const n = plain.length + clashes.filter((f) => picks[fileKey(f)] === "run").length;
  return (
    <div className="b3-sub" data-b3-put={r.id}>
      <div className="b3-row">
        <button className="oo-b oo-st" data-b3="put" disabled={busy || copy.state !== "ready" || !REPORTED.includes(r.state)} title="Lists the files first; nothing is written before your second press" onClick={() => ask()}>Put in folder</button>
        {done.map((p) => <span key={p.id} className="b3-note">put {dt(p.writtenAt ?? p.at)}, {p.files.filter((f) => f.wrote).length} files{p.undoneBy ? " · undone" : <> <button className="oo-b oo-st" data-b3="put-undo" disabled={busy} onClick={() => ask(p.id)}>Undo this put</button></>}</span>)}
      </div>
      {open && busy && !look && <p className="b3-note">Looking</p>}
      {look?.state === "failed" && !busy && <p className="b3-bad">{look.error}</p>}
      {look?.state === "look" && (look.files.length === 0 ? <p className="b3-note">The real folder holds this already: nothing to write</p> : (
        <div className="b3-look">
          {clashes.map((f) => (
            <div key={fileKey(f)} className="b3-row"><code>{f.real}\{f.rel}</code>
              {(["real", "run"] as const).map((k) => <label key={k} className="b3-lab"><input type="radio" name={`${look.id}.${fileKey(f)}`} checked={picks[fileKey(f)] === k} disabled={k === "run" && f.before === "link"}
                onChange={() => setPicks({ ...picks, [fileKey(f)]: k })} /> {k === "real" ? "keep the real one" : "the run's"}</label>)}
            </div>
          ))}
          <ul className="b3-files">{plain.slice(0, 10).map((f) => <li key={fileKey(f)}>{f.do === "remove" ? "remove" : f.before ? "change" : "add"} <code>{f.rel}</code></li>)}</ul>
          {plain.length > 10 && <p className="b3-note">and {plain.length - 10} more</p>}
          <div className="b3-row">
            <Armed label={`Write ${n} files`} again={`Press again: write ${n}`} data="put-write" disabled={busy || left > 0}
              onGo={() => sendPut(plan, r.id, { stage: "write", undo: look.of ?? "", digest: look.digest, picks }).then(setCmd, (e) => setBad(errText(e)))} />
            <button className="oo-b oo-st" onClick={() => setOpen("")}>Close, write nothing</button>
            {left > 0 && <span className="b3-need">{left} not picked</span>}
          </div>
        </div>
      ))}
      {cmd && !busy && c?.status === "done" && c.stage === "write" && <p className="b3-note">{c.said}</p>}
      {cmd && !busy && c?.status === "failed" && <p className="b3-bad">{c.error}</p>}
      <Note text={bad} bad />
    </div>
  );
}
