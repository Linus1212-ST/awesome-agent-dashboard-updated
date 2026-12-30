// G12 (builder 1): the KB records in the Office's own pane (the owner, 2026-12-30: G12 "A. Build in the Office", "B.
// Office-made controls per gap"). Three tabs: Records (type chips with counts, the important filter, a search by meaning
// and words on every plugged box, newest first and important first, 10 a page; a record opens whole with its important
// mark, versions and links), Topic page and Human copy. The same reads and writes as the Records tab (Records.tsx):
// useRecords, the bridges' /text search, recordsTopic and recordsCopy, and the important mark's update.
import { useMemo, useState } from "react";
import { OfficePane } from "./OfficePane";
import { REC_TYPES, answerLine, useRecords, type Rec } from "./Records";
import { boxes } from "./bridge";
import { byId as once, fuse, silent, type FromBox } from "./eachBox";
import { bridgePostEach } from "./FileView";
import { doc, ownerOf, updateDoc } from "./fs";
import { db } from "./firebase";
import { Md } from "./Markdown";
import { dd, mday } from "./fmt";
import { Part, errWords } from "./OfficeB1Bits";

type Tab = "records" | "topic" | "copy";
type RecType = Rec["type"];

// the important mark, as the Records tab writes it (Records.tsx setImportant): the owner's own press sets it or takes it off
const setImportant = (r: Rec, on: boolean) =>
  updateDoc(doc(db, "records", r.id), { important: on, importantAt: new Date().toISOString(), importantBy: "owner", importantWords: on ? "marked on the Knowledge page" : "mark taken off on the Knowledge page" });

export function RecordsPane({ q, onClose, onBack }: { q?: string; onClose: () => void; onBack?: () => void }) {
  const rows = useRecords(true);
  const [tab, setTab] = useState<Tab>("records");
  const [pick, setPick] = useState<string | null>(null);
  const rec = pick ? (rows ?? []).find((r) => r.id === pick) : undefined;
  const tabs: [Tab, string][] = [["records", "Records"], ["topic", "Topic page"], ["copy", "Human copy"]];
  return (
    <OfficePane kind="records" label="Records" title={rec ? `Record ${rec.id}` : "Records"} onClose={onClose} onBack={onBack} wide>
      {!rec && (
        <div className="oo-tabs" role="tablist">
          {tabs.map(([k, label]) => <button key={k} className="oo-b oo-st" role="tab" aria-selected={tab === k} data-tab={k} onClick={() => setTab(k)}>{label}</button>)}
        </div>
      )}
      {rows === null ? <p className="ob1-muted" aria-busy="true">Loading records</p>
        : rec ? <RecordView r={rec} rows={rows} onPick={setPick} onList={() => setPick(null)} />
        : tab === "records" ? <RecordList rows={rows} first={q ?? ""} onPick={setPick} />
        : <Made rows={rows} kind={tab} />}
    </OfficePane>
  );
}

function RecordList({ rows, first, onPick }: { rows: Rec[]; first: string; onPick: (id: string) => void }) {
  const [type, setType] = useState<RecType | "all">("all");
  const [imp, setImp] = useState(false);
  const [q, setQ] = useState(first);
  const [hits, setHits] = useState<{ ids: string[]; how: string } | string | null>(null);
  const [off, setOff] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [n, setN] = useState(10);
  // the search of the Records tab (Records.tsx RecordsSide go): every box that keeps its own records, ranked together
  async function go() {
    if (!q.trim()) return setHits(null);
    setBusy(true); setOff([]);
    try {
      const list = await boxes();
      const all = await bridgePostEach<{ how: string; results: { id: string; meaning?: number | null; wordShare?: number }[] }>("/text", { records: q, type: type === "all" ? "" : type }, list);
      setOff(silent(all));
      const got = all.flatMap((a) => {
        const url = list.find((b) => b.name === a.box)?.url;
        return (a.got?.results ?? []).filter((r) => (ownerOf("records", r.id) ?? url) === url).map((r) => ({ ...r, words: r.wordShare ?? 0 }));
      });
      const how = all.filter((a) => a.got).map((a) => `${a.box}: ${a.got!.how}`).join(" · ");
      setHits(how ? { ids: fuse(once(got, (r) => r.id)).map((r) => r.id), how } : null);
    } catch (e) { setHits(errWords(e)); }
    setBusy(false); setN(10);
  }
  const byId = useMemo(() => new Map(rows.map((r) => [r.id, r])), [rows]);
  const base = rows.filter((r) => (type === "all" || r.type === type) && (!imp || r.important === true));
  const shown = hits && typeof hits !== "string"
    ? hits.ids.map((id) => byId.get(id)).filter((r): r is Rec => !!r && base.includes(r))
    : [...base].sort((a, b) => Number(b.important === true) - Number(a.important === true) || b.updatedAt.localeCompare(a.updatedAt));
  return (
    <>
      <div className="ob1-acts" role="group" aria-label="Type">
        {[{ id: "all" as const, name: "all" }, ...REC_TYPES].map((t) => (
          <button key={t.id} className={"oo-b " + (type === t.id ? "oo-go" : "oo-st")} aria-pressed={type === t.id} data-type={t.id} onClick={() => { setType(t.id); setN(10); }}>
            {t.name} {rows.filter((r) => t.id === "all" || r.type === t.id).length}
          </button>
        ))}
        <button className={"oo-b " + (imp ? "oo-go" : "oo-st")} aria-pressed={imp} data-type="important" title="Records marked important: every run of their project gets them first"
          onClick={() => { setImp(!imp); setN(10); }}>important {rows.filter((r) => r.important === true).length}</button>
      </div>
      <div className="ob1-acts">
        <input type="search" className="ob1-grow" value={q} aria-label="Search records" placeholder="Search by meaning and words" onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && go()} />
        <button className="oo-b oo-go" data-act="search" disabled={busy} onClick={go}>{busy ? "Searching" : "Search"}</button>
        {(hits || off.length > 0) && <button className="oo-b oo-st" onClick={() => { setQ(""); setHits(null); setOff([]); }}>Clear</button>}
      </div>
      {typeof hits === "string" && <p className="ob1-bad">{hits}</p>}
      {off.length > 0 && <p className="ob1-bad">Not searched: {off.join(" · ")}</p>}
      <Part title={hits && typeof hits !== "string" ? "Found" : "Newest first"} band="info" extra={`${Math.min(n, shown.length)} of ${shown.length}`} data="records">
        {hits && typeof hits !== "string" && <p className="ob1-muted">{hits.how}</p>}
        <ul className="ob1-rows">
          {shown.slice(0, n).map((r) => (
            <li key={r.id} data-record={r.id}>
              <button className="ob1-row" onClick={() => onPick(r.id)}>
                <span className="ob1-ph" data-rec-type={r.type}>{r.id}</span> {r.important === true && <em className="ob1-tag ob1-imp">important</em>}{r.title}
                <span className="ob1-muted"> · {(r.versions?.length ?? 1) > 1 ? `v${r.versions!.length} · ` : ""}{String(r.area ?? "").replace(/^IMPORTANT:\s*/, "")} · {mday(r.updatedAt)}{r.cited ? ` · cited ${r.cited}x` : ""}</span>
              </button>
            </li>
          ))}
        </ul>
        {shown.length > n && <button className="oo-b oo-st" data-act="more" onClick={() => setN(n + 10)}>Show 10 more ({shown.length - n} left)</button>}
        {shown.length === 0 && <p className="ob1-muted">No record.</p>}
      </Part>
    </>
  );
}

function RecordView({ r, rows, onPick, onList }: { r: Rec; rows: Rec[]; onPick: (id: string) => void; onList: () => void }) {
  const [state, setState] = useState("");
  const L = r.links ?? {};
  const ids = (list?: string[]) => (list ?? []).length ? (list ?? []).map((id) => <button key={id} className="ob1-file" onClick={() => onPick(id)}>{id}</button>) : <span className="ob1-muted">none</span>;
  const on = r.important === true;
  const kind = REC_TYPES.find((t) => t.id === r.type)?.name.replace(/s$/, "") ?? r.type;
  return (
    <>
      <div className="ob1-acts"><button className="oo-b oo-st" data-act="list" onClick={onList}>‹ All records</button></div>
      <div className="oo-tiles">
        <div className="oo-tile"><b>{kind}</b><span>type</span></div>
        <div className="oo-tile"><b>v{r.versions?.length ?? 1}</b><span>version</span></div>
        <div className="oo-tile"><b>{r.cited ?? 0}x</b><span>cited</span></div>
        <div className="oo-tile"><b>{dd(r.createdAt)}</b><span>made</span></div>
      </div>
      <Part title="Important" band={on ? "bad" : "hold"} extra={on ? `since ${dd(r.importantAt ?? r.updatedAt)}` : undefined} data="important">
        <div className="ob1-acts">
          <button className={"oo-b " + (on ? "oo-st" : "oo-go")} data-act="important" title="An important record goes first into every run of its project"
            onClick={() => setImportant(r, !on).then(() => setState(on ? "Mark taken off" : "Marked important"), (e) => setState(errWords(e)))}>{on ? "Take the mark off" : "Mark important"}</button>
          {state && <span className="ob1-muted" role="status">{state}</span>}
        </div>
      </Part>
      <Part title="Record" band="info" extra={`${r.status ?? ""}${r.area ? " · " + r.area : ""}`} data="text">
        <Md lines text={r.text} cwd="" />
        {r.words && <p><b>The owner's words:</b> {r.words}</p>}
        {r.why && <p><b>Why:</b> <Md line text={r.why} /></p>}
        {r.source && <p className="ob1-muted">source: {r.source}</p>}
        {r.ask && <p><b>Question:</b> {r.ask.title || (r.ask.question ?? "").split("\n")[0]} · <b>your answer:</b> {answerLine(r.ask.now)}</p>}
      </Part>
      <Part title="Versions" band="info" extra={r.versions?.length ?? 1} data="versions">
        <ol className="ob1-rows">
          {[...(r.versions ?? [])].reverse().map((v) => (
            <li key={v.v}><b>v{v.v}</b> · {dd(v.at)}{v.note ? ` · ${v.note}` : ""}{v.words ? <div>the owner: {v.words}</div> : null}</li>
          ))}
        </ol>
      </Part>
      <Part title="Links" band="info" data="links">
        <p>supersedes: {ids(L.supersedes)} · superseded by: {ids(L.supersededBy)}</p>
        <p>duplicate of: {L.duplicateOf ? ids([L.duplicateOf]) : <span className="ob1-muted">none</span>} · its duplicates: {ids(L.duplicates)}</p>
        {L.retryOf && <p>retry of {ids([L.retryOf])}: {L.newReason}</p>}
        <p>applies to: {r.plan ? `plan ${r.plan.slice(0, 8)}${r.step ? " step " + r.step : ""}` : <span className="ob1-muted">no plan</span>}{(r.files ?? []).length > 0 ? ` · files ${r.files!.join(", ")}` : ""}</p>
        <p className="ob1-muted">{rows.filter((x) => x.plan && x.plan === r.plan && x.id !== r.id).length} more records of the same plan</p>
      </Part>
    </>
  );
}

/** the topic page (records.py topic_page) and the human copy (records copy), one per box that keeps its own records */
function Made({ rows, kind }: { rows: Rec[]; kind: "topic" | "copy" }) {
  const areas = useMemo(() => [...new Set(rows.map((r) => r.area ?? "general"))].sort(), [rows]);
  const [about, setAbout] = useState("");
  const [area, setArea] = useState("");
  const [all, setAll] = useState<FromBox<{ text: string }>[] | string | null>(null);
  const [busy, setBusy] = useState(false);
  const make = () => {
    if (kind === "topic" && !about.trim()) return;
    setBusy(true);
    boxes().then((list) => bridgePostEach<{ text: string }>("/text", kind === "topic" ? { recordsTopic: about, area } : { recordsCopy: area }, list))
      .then(setAll, (e) => setAll(errWords(e))).finally(() => setBusy(false));
  };
  return (
    <>
      <Part title={kind === "topic" ? "Topic page" : "Human copy"} band="go" data={kind}>
        <div className="ob1-acts">
          {kind === "topic" && <input type="text" className="ob1-grow" value={about} aria-label="A topic in a few words" placeholder="A topic in a few words"
            onChange={(e) => setAbout(e.target.value)} onKeyDown={(e) => e.key === "Enter" && make()} />}
          <select value={area} onChange={(e) => setArea(e.target.value)} aria-label="Area">
            <option value="">every area</option>
            {areas.map((a) => <option key={a} value={a}>{a}</option>)}
          </select>
          <button className="oo-b oo-go" data-act={kind} disabled={busy || (kind === "topic" && !about.trim())} onClick={make}>{busy ? "Making" : kind === "topic" ? "Make the page" : "Make the copy"}</button>
        </div>
      </Part>
      {typeof all === "string" && <p className="ob1-bad">{all}</p>}
      {Array.isArray(all) && all.map(({ box, got, error }) => (
        <Part key={box} title={box} band={got ? "info" : "bad"} extra={got ? (kind === "topic" ? about : area || "every area") : "no answer"} data={"made-" + box}>
          {got ? <Md lines text={got.text} cwd="" /> : <p className="ob1-bad">{error}</p>}
        </Part>
      ))}
    </>
  );
}
