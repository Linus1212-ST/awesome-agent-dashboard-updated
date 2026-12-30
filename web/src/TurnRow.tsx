// One item that waits for you in the Office, with its buttons (kept from the pixel Office, 2026-12-08: "Answer and Approve
// buttons, and XP ... I'll need this next"). They write what the Inbox tab writes (saveDraft for a question, so a batch
// still goes together; a result shows the Inbox card itself, office mode, whose buttons write what the Inbox writes).
// A question reads like one asked in a chat (the owner, 2026-12-29: "make the options a checkbox where the whole row can
// be ticked, like orca / claude asks"): every option is one row to press, then your own words, then one Send.
import { useState } from "react";
import { announce } from "./announce";
import { answerItem, batchOf, saveDraft, type InboxItem, type Plan } from "./data";
import { ago } from "./fmt";
import { ApproveLists, InboxView } from "./Inbox";
import { useKept } from "./kept";
import { Md } from "./Markdown";
import type { OAsk } from "./office";
import { useOfficeNav } from "./OfficePane";
import { onSendKey } from "./sendKey";

// What the buttons of Your turn do, and what they need. The tab passes the real writes; a check passes its own.
export type TurnActs = { answer: (q: InboxItem, batch: InboxItem[], choice: string, text: string) => Promise<unknown>; approve: (r: InboxItem) => Promise<unknown> };
/** where: the project and plan the item belongs to, when the list holds more than one plan */
export type Turn = { items: InboxItem[]; plan?: Plan; where?: string; onOpen?: (id: string) => void; onDetails?: (id: string) => void; acts: TurnActs };
export const ACTS: TurnActs = { answer: (q, batch, choice, text) => saveDraft(q, batch, choice, text), approve: (r) => answerItem(r.id, "Approve", "") };

/** The labels ticked after a press on one: several picks keep the asked order, a single pick is replaced, or cleared by a second press */
export const tick = (labels: string[], on: string[], label: string, multi?: boolean): string[] =>
  multi ? labels.filter((l) => (l === label) !== on.includes(l)) : on.includes(label) ? [] : [label];

export function TurnRow({ x, turn }: { x: OAsk; turn: Turn }) {
  const item = turn.items.find((i) => i.id === x.id);
  const nav = useOfficeNav();
  const [own, setOwn] = useState<string[] | null>(null); // null: not touched yet, the saved answer shows
  const [text, setText, sent] = useKept(`question.${x.id}`, item?.draft?.text ?? ""); // the Inbox's own draft of this question
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const top = <p className="ask-top"><span>{[x.kind === "result" ? "To review" : "Question", turn.where, x.step && `step ${x.step}`].filter(Boolean).join(" · ")}</span><span>{ago(new Date(x.a * 1000).toISOString())}</span></p>;
  if (!item || item.status !== "open") return <div className="ask" data-turn={x.id}>{top}<b className="ask-q">{x.title}</b>{item && item.status !== "open" && <p className="muted">Answered, on its way to the session</p>}</div>;
  // Details (the owner, 2026-12-08: "make a \"Details\" button which clicked will show a popup with full details of the inbox
  // like in the inbox screen"): the popup holds the Inbox screen's own card of this item.
  const details = turn.onDetails && <button type="button" className="oo-link" data-act="details" onClick={() => turn.onDetails!(item.id)}>Details</button>;
  // a result shows what to review, the Inbox's own card (work, report, files, its questions), with Approve, Reject, the
  // note and Open in Inbox at the end of it (the owner, 2026-12-27: "In the office view when need review but no show the
  // body or what need to review, add the body with the approve/reject/functional buttons at the end of the scroll")
  if (x.kind === "result") {
    return (
      <div className="ask of-review" data-turn={x.id}>
        {top}<b className="ask-q">{x.title}</b>{details}
        <InboxView item={item} plan={turn.plan} items={turn.items} office={{ onOpen: turn.onOpen ? () => turn.onOpen!(item.id) : undefined }} />
      </div>
    );
  }
  const batch = batchOf(item, turn.items), labels = item.options.map((o) => o.label), saved = item.draft?.choice ?? "";
  const on = own ?? (item.multi ? labels.filter((l) => saved.split(", ").includes(l)) : saved ? [saved] : []);
  const left = batch.filter((q) => q.status === "open" && !q.draft && q.id !== item.id).length;
  const empty = !on.length && !text.trim();
  const send = async () => {
    setBusy(true); setError("");
    try { await turn.acts.answer(item, batch, on.join(", "), text.trim()); sent(); announce(left ? "Answer saved" : "Answer sent"); }
    catch (e) { setError(String((e as { code?: string }).code ?? e)); }
    setBusy(false);
  };
  // approvals and suggestions are answered in the Office's own card pane (G3: Allow / Deny, Accept / Decline)
  if ((item.kind === "approval" || item.kind === "suggestion") && nav) {
    return (
      <div className="ask" data-turn={x.id}>
        {top}<b className="ask-q">{x.title}</b>
        {item.text && item.text !== item.title && <Md text={item.text} cwd={item.cwd} />}
        <ApproveLists q={item} />
        <div className="ask-end">
          <button type="button" className="oo-b oo-go" data-act="answer-here" onClick={() => nav.openItem(item.id)}>
            {item.kind === "approval" ? "Allow or Deny" : "Accept or Decline"}
          </button>
          {details}{turn.onOpen && <button type="button" className="oo-link" onClick={() => turn.onOpen!(item.id)}>Open in Inbox ↗</button>}
        </div>
      </div>
    );
  }
  return (
    <form className="ask" data-turn={x.id} onSubmit={(e) => { e.preventDefault(); if (!busy && !empty) void send(); }}>
      {top}<b className="ask-q" id={"ask-" + x.id}>{x.title}</b>
      {item.text && item.text !== item.title && <Md text={item.text} cwd={item.cwd} />}
      <ApproveLists q={item} />
      {labels.length > 0 && (
        <div className="ask-opts" role={item.multi ? "group" : "radiogroup"} aria-labelledby={"ask-" + x.id}>
          {item.multi && <p className="muted">Tick all that fit</p>}
          {item.options.map((o, n) => {
            const press = () => { setOwn(tick(labels, on, o.label, item.multi)); setError(""); };
            return (
              <label key={n} className="ask-opt" data-act="pick">
                {/* a radio tells of a press on the ticked row only by its click */}
                <input type={item.multi ? "checkbox" : "radio"} name={x.id} disabled={busy} checked={on.includes(o.label)} onChange={press} onClick={() => { if (!item.multi && on.includes(o.label)) press(); }} />
                <span><b>{o.label}</b>{item.recommended === n && <span className="tag">Recommended</span>}
                  {(o.detail || o.differs) && <small><Md line text={[o.detail, o.differs && "≠ " + o.differs].filter(Boolean).join(" · ")} /></small>}
                  {o.example && <small>{nav ? "Its drawing is in its card" : "Its drawing is in the Inbox"}</small>}</span>
              </label>
            );
          })}
        </div>
      )}
      <textarea rows={1} value={text} aria-label="Your own answer" placeholder={labels.length ? "Something else, or a note" : "Your answer"} onKeyDown={onSendKey(() => void send(), busy || empty)} onChange={(e) => { setText(e.target.value); setError(""); }} />
      {error && <p className="oo-bad">{error}</p>}
      <div className="ask-end">
        <button className="oo-b oo-go" disabled={busy || empty} data-act="send" title={empty ? "Tick an option or write an answer first" : undefined}>{busy ? "Sending" : left ? "Save answer" : "Send answer"}</button>
        {nav && <button type="button" className="oo-b oo-st" disabled={busy} data-act="card" title="The whole card: drawings, a written answer, Ask back, Temp, Hold" onClick={() => nav.openItem(item.id)}>Card</button>}
        {left > 0 && <span className="muted">{saved ? `Saved: ${saved}. ` : ""}Sent when {left === 1 ? "1 more question of this group is" : `${left} more questions of this group are`} answered</span>}
        {details}{turn.onOpen && <button type="button" className="oo-link" onClick={() => turn.onOpen!(item.id)}>Open in Inbox ↗</button>}
      </div>
    </form>
  );
}
