// One line of what waits for you, with its buttons (kept from the pixel Office, 2026-12-08: "Answer and Approve buttons,
// and XP ... I'll need this next"). They write what the Inbox tab writes (saveDraft for a question, so a batch still goes
// together; a result shows the Inbox card itself, office mode, whose buttons write what the Inbox writes). Nothing here starts a run.
import { useState } from "react";
import { answerItem, batchOf, saveDraft, type InboxItem, type Plan } from "./data";
import { ApproveLists, InboxView } from "./Inbox";
import { Md } from "./Markdown";
import { dur, type OAsk } from "./office";
import { useOfficeNav } from "./OfficePane";

// What the buttons of Your turn do, and what they need. The tab passes the real writes; a check passes its own.
export type TurnActs = { answer: (q: InboxItem, batch: InboxItem[], choice: string) => Promise<unknown>; approve: (r: InboxItem) => Promise<unknown> };
export type Turn = { items: InboxItem[]; plan?: Plan; onOpen?: (id: string) => void; onDetails?: (id: string) => void; acts: TurnActs };
export const ACTS: TurnActs = { answer: (q, batch, choice) => saveDraft(q, batch, choice, ""), approve: (r) => answerItem(r.id, "Approve", "") };

/** One line of Your turn on Now, with its buttons. A pick is sent only by its own Send press; Approve takes two presses. */
export function TurnRow({ x, T, turn }: { x: OAsk; T: number; turn: Turn }) {
  const item = turn.items.find((i) => i.id === x.id);
  const nav = useOfficeNav();
  const [pick, setPick] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const head = x.kind === "result" ? <><span className="of-dot review" />Review{x.step ? " of " + x.step : ""}: {x.title} · waits {dur(T - x.a)}</>
    : <><span className="of-dot needs" />Question{x.step ? " on " + x.step : ""}: {x.title} · waits {dur(T - x.a)}</>;
  if (!item || item.status !== "open") return <div className="of-row" data-turn={x.id}>{head}{item && item.status !== "open" && <span className="muted small"> · answered, on its way to the session</span>}</div>;
  const run = async (f: () => Promise<unknown>) => {
    setBusy(true); setError("");
    try { await f(); } catch (e) { setError(String((e as { code?: string }).code ?? e)); }
    setBusy(false);
  };
  // Details (the owner, 2026-12-08: "make a \"Details\" button which clicked will show a popup with full details of the inbox
  // like in the inbox screen"): the popup holds the Inbox screen's own card of this item.
  const open = <>
    {turn.onDetails && <button disabled={busy} data-act="details" onClick={() => turn.onDetails!(item.id)}>Details</button>}
    {turn.onOpen && <button disabled={busy} onClick={() => turn.onOpen!(item.id)}>Open in Inbox</button>}
  </>;
  // a result shows what to review, the Inbox's own card (work, report, files, its questions), with Approve, Reject, the
  // note and Open in Inbox at the end of it (the owner, 2026-12-27: "In the office view when need review but no show the
  // body or what need to review, add the body with the approve/reject/functional buttons at the end of the scroll")
  if (x.kind === "result") {
    return (
      <div className="of-row of-review" data-turn={x.id}>
        {head}
        {turn.onDetails && <div className="of-acts"><button data-act="details" onClick={() => turn.onDetails!(item.id)}>Details</button></div>}
        <InboxView item={item} plan={turn.plan} items={turn.items} office={{ onOpen: turn.onOpen ? () => turn.onOpen!(item.id) : undefined }} />
      </div>
    );
  }
  const batch = batchOf(item, turn.items), saved = item.draft?.choice ?? "";
  const left = batch.filter((q) => q.status === "open" && !q.draft && q.id !== item.id).length;
  const plain = item.options.length > 0 && !item.multi; // several picks or a written answer: in the Inbox
  return (
    <div className="of-row" data-turn={x.id}>
      {head}
      <details className="of-more">
        <summary>Details ({item.options.length} option{item.options.length === 1 ? "" : "s"})</summary>
        {item.text && item.text !== item.title && <Md text={item.text} cwd={item.cwd} />}
        <ApproveLists q={item} />
        {item.options.map((o, n) => (
          <div key={n} className="small"><b>({String.fromCharCode(97 + n)}) {o.label}</b>{o.detail ? " · " + o.detail : ""}{o.differs ? " · ≠ " + o.differs : ""}{o.example ? (nav ? " · drawing in its card" : " · drawing in the Inbox") : ""}</div>
        ))}
      </details>
      <div className="of-acts">
        {plain && item.options.map((o, n) => (
          <button key={n} className={(pick || saved) === o.label ? "of-opt on" : "of-opt"} disabled={busy} data-act="pick" onClick={() => setPick(pick === o.label ? "" : o.label)}>
            ({String.fromCharCode(97 + n)}) {o.label}{item.recommended === n && <span className="tag">Recommended</span>}
          </button>
        ))}
        {plain && pick && <button className="primary" disabled={busy} data-act="send" onClick={() => run(() => turn.acts.answer(item, batch, pick)).then(() => setPick(""))}>{left ? "Save answer" : "Send answer"}: {pick}</button>}
        {plain && nav && <button disabled={busy} data-act="card" title="The whole card: drawings, a written answer, Ask back, Temp, Hold" onClick={() => nav.openItem(item.id)}>Card</button>}
        {open}
      </div>
      {/* the rest is answered in the Office's own card (the owner, 2026-12-30, G2 "A. Build in the Office", "B. Office-made
          controls per gap"): several picks, a written answer, Allow / Deny, Accept / Decline open the card pane */}
      {!plain && (nav ? (
        <div className="of-acts">
          <button className="primary" data-act="answer-here" onClick={() => nav.openItem(item.id)}>
            {item.kind === "approval" ? "Allow or Deny" : item.kind === "suggestion" ? "Accept or Decline" : item.multi ? "Pick several" : "Write the answer"}
          </button>
        </div>
      ) : <p className="muted small">{item.multi ? "This question takes several picks" : "This question takes a written answer"}: answer it in the Inbox.</p>)}
      {saved && <p className="muted small">Saved: {saved}.{left ? ` ${left} more question${left > 1 ? "s" : ""} of this batch wait${left > 1 ? "" : "s"} for an answer; all go together.` : ""}</p>}
      {plain && pick && left > 0 && <p className="muted small">This question is 1 of {batch.length} asked together: the answers go when every one has an answer ({left} left after this).</p>}
      {error && <p className="bad small">{error}</p>}
    </div>
  );
}
