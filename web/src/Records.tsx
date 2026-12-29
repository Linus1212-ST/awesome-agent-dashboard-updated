import { useEffect, useMemo, useState } from "react";
import { ListFilter, typedInto, useListFilter } from "./ListFilter";
import { passes } from "./filter";
import { namesOf, recordFields } from "./filterFields";
import { useAllPlans, useProjects } from "./data";
import { useEndLoad } from "./endLoad";
import { boxes } from "./bridge";
import { byId as once, fuse, silent, type FromBox } from "./eachBox";
import { bridgePostEach } from "./FileView";
import { ownerOf } from "./fs";
import { collection, doc, getDocs, limit, onSnapshot, orderBy, query, isGone, startAfter, updateDoc, useUpKey, where, type QueryDocumentSnapshot } from "./fs";
import { db } from "./firebase";
import { Md } from "./Markdown";
import { Section } from "./Section";
import { useActive } from "./pageReads";
import { cutAt, dd, mday } from "./fmt";

// Records with ids (plan bf73af63 step F1; the owner, 2026-11-18, on the KB mockup: "good add this to plan"; "I pick
// best"). The knowledge base for the owner: type filters, search (meaning + words, Ollama on the PC), each record's
// versions with the owner's words, its links and a graph, and a human copy per area (bridge records.py).
export type Rec = {
  id: string; type: RecType; n: number; text: string; title: string; words?: string; why?: string; source?: string; area?: string;
  plan?: string; project?: string; step?: string; files?: string[]; status?: string; cited?: number; createdAt: string; updatedAt: string; kind?: string;
  important?: boolean; importantAt?: string; importantWords?: string; importantBy?: string;
  versions?: { v: number; text: string; words?: string; at: string; by?: string; note?: string }[];
  links?: { supersedes?: string[]; supersededBy?: string[]; duplicateOf?: string; duplicates?: string[]; retryOf?: string; newReason?: string };
  ask?: Ask; askMore?: AskLite[];
};
// The question inside a record (bridge asks.py; the owner, 2026-12-29: "improve it by save the question inside so next
// time query can understand what is the question and what is my answer"): the question whole, its options, what it
// was asked about, the answer now, each answer before, and every ask of it. key "": the record only names the question.
type AskEntry = { item?: string; at?: string; choice?: string; note?: string; said?: { text?: string; was?: string }[] };
type AskLite = { item?: string; title?: string; choice?: string; note?: string };
export type Ask = {
  key?: string; item?: string; title?: string; question?: string; options?: { label?: string; detail?: string }[]; recommended?: string;
  about?: Record<string, string>; askedAt?: string; now?: AskEntry; before?: AskEntry[]; asks?: AskEntry[];
};
export const answerLine = (e?: AskEntry | AskLite) => (e?.choice ?? "") + (e?.choice && e?.note ? "; note: " : "") + (e?.note ?? "");
type RecType = "dec" | "att" | "les" | "rule" | "find";
export const REC_TYPES: { id: RecType; name: string; color: string }[] = [
  { id: "dec", name: "decisions", color: "#5aa9e6" }, { id: "att", name: "attempts", color: "#f2a65a" },
  { id: "les", name: "lessons", color: "#7bd389" }, { id: "rule", name: "rules", color: "#c792ea" },
  { id: "find", name: "findings", color: "#f07178" },
];
const color = (t: string) => REC_TYPES.find((x) => x.id === t)?.color ?? "#888";

// One live listener per type, newest 500 first (a bridge read returns at most 500, dataapi.py MAX_LIMIT), and the
// older ones of a type that has more read once in pages of 500 (the import alone made 466 decisions).
const CAP = 500;
export function useRecords(on: boolean): Rec[] | null {
  const [byType, setByType] = useState<Record<string, Rec[]>>({});
  const [older, setOlder] = useState<Record<string, Rec[]>>({});
  const active = useActive();
  useEffect(() => {
    if (!active || !on) return;
    const offs = REC_TYPES.map((t) => onSnapshot(query(collection(db, "records"), where("type", "==", t.id), orderBy("n", "desc"), limit(CAP)), (s) => {
      setByType((m) => ({ ...m, [t.id]: s.docs.map((d) => d.data() as Rec) }));
      if (s.docs.length === CAP) void loadOlder(t.id, s.docs.at(-1)!).then((rows) => setOlder((m) => ({ ...m, [t.id]: rows })));
    }));
    return () => offs.forEach((f) => f());
  }, [active, on]);
  useUpKey(); // drawn again when a bridge goes off or comes back
  const got = REC_TYPES.filter((t) => byType[t.id]);
  return got.length < REC_TYPES.length ? null : got.flatMap((t) => [...byType[t.id], ...(older[t.id] ?? []).filter((r) => !isGone("records", r.id))]);
}

async function loadOlder(type: string, after: QueryDocumentSnapshot): Promise<Rec[]> {
  const out: Rec[] = [];
  for (let last = after; ;) {
    const s = await getDocs(query(collection(db, "records"), where("type", "==", type), orderBy("n", "desc"), startAfter(last), limit(CAP)));
    out.push(...s.docs.map((d) => d.data() as Rec));
    if (s.docs.length < CAP) return out;
    last = s.docs.at(-1)!;
  }
}

export function RecordsSide({ rows, picked, onPick }: { rows: Rec[] | null; picked?: string; onPick: (id: string) => void }) {
  const [type, setType] = useState<RecType | "all">("all");
  const [area, setArea] = useState("all");
  const [imp, setImp] = useState(false); // only the records the owner marked important
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<{ ids: string[]; how: string } | string | null>(null);
  const [off, setOff] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [n, setN] = useState(60);
  const areas = useMemo(() => [...new Set((rows ?? []).map((r) => r.area ?? "general"))].sort(), [rows]);
  async function go() {
    if (!q.trim()) return setHits(null);
    setBusy(true);
    setOff([]);
    try {
      // every box that keeps its own records (a box on another's database holds no other ones): the hits ranked together;
      // a hit whose id belongs to another box's record here is left out, it would open that other record
      const list = await boxes();
      const all = await bridgePostEach<{ how: string; results: { id: string; meaning?: number | null; wordShare?: number }[] }>("/text", { records: q, type: type === "all" ? "" : type }, list);
      setOff(silent(all));
      const rows = all.flatMap((a) => {
        const url = list.find((b) => b.name === a.box)?.url;
        return (a.got?.results ?? []).filter((r) => (ownerOf("records", r.id) ?? url) === url).map((r) => ({ ...r, words: r.wordShare ?? 0 }));
      });
      const how = all.filter((a) => a.got).map((a) => `${a.box}: ${a.got!.how}`).join(" · ");
      setHits(how ? { ids: fuse(once(rows, (r) => r.id)).map((r) => r.id), how } : null);
    } catch (e) {
      setHits(String((e as Error).message ?? e));
    }
    setBusy(false);
  }
  const byId = new Map((rows ?? []).map((r) => [r.id, r]));
  // the list filter (the owner, 2026-12-28): many values of many fields; it works on the rows the chips above leave
  const lf = useListFilter("records");
  const lfProjects = useProjects(), lfPlans = useAllPlans();
  const lfFields = useMemo(() => recordFields(namesOf(lfProjects, lfPlans)), [lfProjects, lfPlans]);
  const chipped = useMemo(() => (rows ?? []).filter((r) => (type === "all" || r.type === type) && (area === "all" || (r.area ?? "general") === area) && (!imp || r.important === true)), [rows, type, area, imp]);
  const base = lf.active ? chipped.filter((r) => passes(r, lfFields, lf.picks)) : chipped;
  const shown = hits && typeof hits !== "string"
    ? hits.ids.map((id) => byId.get(id)).filter((r): r is Rec => !!r && base.includes(r))
    : [...base].sort((a, b) => Number(b.important === true) - Number(a.important === true) || b.updatedAt.localeCompare(a.updatedAt)); // important first
  const end = useEndLoad<HTMLLIElement>(() => setN((x) => x + 60), shown.length > n, n);
  return (
    <div className="records-side" data-records-side>
      <div className="pad">
        <div className="chips">
          {[{ id: "all" as const, name: "all" }, ...REC_TYPES].map((t) => (
            <button key={t.id} className={type === t.id ? "chip on" : "chip"} onClick={() => setType(t.id)}>
              {t.id} <span className="muted">{(rows ?? []).filter((r) => t.id === "all" || r.type === t.id).length}</span>
            </button>
          ))}
          <button className={imp ? "chip on" : "chip"} onClick={() => setImp(!imp)} data-records-important title="Records marked important: every run of their project gets them first">
            important <span className="muted">{(rows ?? []).filter((r) => r.important === true).length}</span>
          </button>
        </div>
        <select value={area} onChange={(e) => setArea(e.target.value)} title="Area">
          <option value="all">every area</option>
          {areas.map((a) => <option key={a} value={a}>{a}</option>)}
        </select>
        <div className="local-search">
          <input value={q} placeholder="Search records (meaning and words, on every plugged box)" onChange={(e) => setQ(typedInto(lf, lfFields, chipped)(e.target.value))}
            onKeyDown={(e) => e.key === "Enter" && go()} />
          <button disabled={busy} onClick={go}>{busy ? "Searching" : "Search"}</button>
          {(hits || off.length > 0) && <button onClick={() => (setQ(""), setHits(null), setOff([]))}>Clear</button>}
        </div>
        <ListFilter f={lf} fields={lfFields} rows={rows ? chipped : null} what="records" q={q} onQ={setQ} />
        {typeof hits === "string" && <p className="bad small">{hits}</p>}
        {off.length > 0 && <p className="bad small" data-records-off>Not searched: {off.join(" · ")}</p>}
        {hits && typeof hits !== "string" && <p className="muted small">{shown.length} found · {hits.how}</p>}
      </div>
      <ul className="list">
        {rows === null && <li className="muted">Loading</li>}
        {shown.slice(0, n).map((r) => (
          <li key={r.id} className={r.id === picked ? "row on" : "row"} onClick={() => onPick(r.id)} data-record={r.id}>
            <span className="rec-id" style={{ borderColor: color(r.type) }}>{r.id}</span>
            <div className="grow">
              <div className="title">{r.important === true && <ImportantTag />}{cutAt(r.title, 100)}</div>
              {/* the short line: the version only above 1, the area once (the mark already says important), a short date (the owner, 2026-12-28: "the text in all area I see mostly no need display so first is optimize it"; his pick on the preview: "A. Build all as shown") */}
              <div className="muted small" title={`v${r.versions?.length ?? 1} · ${r.area} · ${dd(r.updatedAt)}`}>
                {(r.versions?.length ?? 1) > 1 ? `v${r.versions!.length} · ` : ""}{r.type === "att" ? `${r.status} · ` : r.status && r.status !== "active" ? `${r.status} · ` : ""}{String(r.area ?? "").replace(/^IMPORTANT:\s*/, "")} · {mday(r.updatedAt)}
                {r.cited ? ` · cited ${r.cited}x` : ""}
              </div>
            </div>
          </li>
        ))}
        {shown.length > n && <li ref={end} className="row muted" onClick={() => setN(n + 60)}>Show more ({shown.length - n} left)</li>}
        {rows !== null && shown.length === 0 && <li className="muted">No record.</li>}
      </ul>
    </div>
  );
}

export function RecordsView({ rows, picked, onPick }: { rows: Rec[] | null; picked?: string; onPick: (id: string) => void }) {
  const r = (rows ?? []).find((x) => x.id === picked);
  return (
    <>
      {!r ? <p className="muted">Pick a record on the left. {rows ? `${rows.length} records.` : ""}</p> : <RecordCard r={r} rows={rows ?? []} onPick={onPick} />}
      <TopicPage rows={rows ?? []} />
      <HumanCopy rows={rows ?? []} />
    </>
  );
}

// The important mark (the owner, 2026-12-24: "I want important for this knowledge"; "A. A real mark: shown first in every
// run and on the Knowledge page"): the bridge gives every run of the record's project its important records first
// (records.py gate_for_run). The owner's own press sets it or takes it off; an agent needs the owner's words.
const IMPORTANT = { border: "1px solid var(--wait-fg)", color: "var(--wait-fg)", borderRadius: 4, padding: "0 0.35rem", marginRight: "0.4rem", fontSize: "0.8125rem", fontWeight: 700, whiteSpace: "nowrap" } as const;
const ImportantTag = () => <span style={IMPORTANT} data-important>important</span>;
const setImportant = (r: Rec, on: boolean) =>
  updateDoc(doc(db, "records", r.id), { important: on, importantAt: new Date().toISOString(), importantBy: "owner", importantWords: on ? "marked on the Knowledge page" : "mark taken off on the Knowledge page" });

// The question of a record, as the owner picked it on the preview (2026-12-29, "B. Question as a fold"): one line
// with the question and the answer under the record's text, the rest in a fold that starts closed.
function AskFold({ r, ask }: { r: Rec; ask: Ask }) {
  const now = ask.now ?? {}, before = ask.before ?? [], asks = ask.asks ?? [], more = r.askMore ?? [], names = !ask.key;
  const picked = (l?: string) => !!l && (now.choice === l || (now.choice ?? "").split(" + ").some((p) => p.trim() === l));
  const was = (l?: string) => !!l && before.some((b) => b.choice === l);
  const about = Object.entries(ask.about ?? {}).filter(([k]) => k !== "session").map(([k, v]) => `${k} ${String(v).slice(0, 8)}`).join(" · ") || "no plan, no review";
  return (
    <>
      <p className="small" data-ask-line>
        <b>Question:</b> {ask.title || (ask.question ?? "").split("\n")[0]} · <b>your answer:</b> {answerLine(now)}
        {before.length > 0 && <span className="muted"> · before: {answerLine(before[before.length - 1])}</span>}
      </p>
      <Section id="records.ask" title={`Question and answers (asked ${asks.length}, ${before.length} before)`} open={false}>
        <div className="ask-q" data-ask-question>
          <div className="ask-label">Question{names ? " this record names" : ""}</div>
          <b>{ask.title}</b>
          <div className="muted small">asked {dd(ask.askedAt ?? "")} · about {about} · asked {asks.length} time{asks.length === 1 ? "" : "s"}</div>
        </div>
        <div className="ask-a" data-ask-answer>
          <div className="ask-label">Your answer{names ? " to that question" : ""} · {dd(now.at ?? "")}</div>
          <b>{answerLine(now)}</b>
        </div>
        {before.map((b, i) => <div key={i} className="ask-b small" data-ask-before>Before · {dd(b.at ?? "")}: {answerLine(b)}</div>)}
        {names && <p className="muted small">This record names the question; it may not be the record of its answer.</p>}
        {ask.question && <Md text={ask.question} cwd="" />}
        {(ask.options ?? []).length > 0 && (
          <ul className="ask-opts small" data-ask-options>
            {(ask.options ?? []).map((o, i) => (
              <li key={i} className={picked(o.label) ? "picked" : was(o.label) ? "was" : ""}>
                {picked(o.label) && <span className="ask-mark ok">your pick</span>}{!picked(o.label) && was(o.label) && <span className="ask-mark">before</span>}
                <b>{o.label}</b>{o.label === ask.recommended && <span className="muted"> (recommended)</span>}
                {o.detail && <div className="muted">{o.detail}</div>}
              </li>
            ))}
          </ul>
        )}
        <p className="small"><b>Each ask ({asks.length})</b></p>
        <ol className="small" data-ask-asks>
          {asks.map((a, i) => (
            <li key={i}>
              {dd(a.at ?? "")} · question {(a.item ?? "").slice(0, 8)} · <b>{answerLine(a)}</b>
              {(a.said ?? []).map((s, k) => <div key={k} className="muted">written{s.was ? ` as ${s.was}` : ""}: {(s.text ?? "").split("\n")[0]}</div>)}
            </li>
          ))}
        </ol>
        {more.length > 0 && (
          <>
            <p className="small"><b>Other questions it names ({more.length})</b></p>
            <ul className="small">{more.map((m, i) => <li key={i}><b>{m.title}</b>: {answerLine(m)}</li>)}</ul>
          </>
        )}
      </Section>
    </>
  );
}

function RecordCard({ r, rows, onPick }: { r: Rec; rows: Rec[]; onPick: (id: string) => void }) {
  const L = r.links ?? {};
  const link = (id: string) => <button key={id} className="linkish" onClick={() => onPick(id)}>{id}</button>;
  const list = (ids?: string[]) => (ids ?? []).length ? (ids ?? []).map((id, i) => <span key={id}>{i ? ", " : ""}{link(id)}</span>) : <span className="muted">none</span>;
  return (
    <div className="record" data-record-card={r.id}>
      <h2><span className="rec-id" style={{ borderColor: color(r.type) }}>{r.id}</span> {r.important === true && <ImportantTag />}{r.title.slice(0, 160)}</h2>
      <p className="muted small">
        {REC_TYPES.find((t) => t.id === r.type)?.name.replace(/s$/, "")} · v{r.versions?.length ?? 1} · {r.status} · area {r.area}
        {r.kind ? ` · logged as ${r.kind}` : ""} · cited {r.cited ?? 0}x · made {dd(r.createdAt)}
      </p>
      <p className="small">
        <button className="chip" onClick={() => void setImportant(r, r.important !== true)} data-important-toggle>{r.important === true ? "Take the important mark off" : "Mark important"}</button>
        {" "}<span className="muted">{r.important === true ? `Important since ${dd(r.importantAt ?? r.updatedAt)}: every run of this project gets it first.` : <span className="guide">An important record goes first into every run of its project.</span>}</span>
      </p>
      <Md text={r.text} cwd="" />
      {r.words && <p className="small"><b>The owner's words:</b> {r.words}</p>}
      {r.why && <p className="small"><b>Why:</b> <Md line text={r.why} /></p>}
      {r.source && <p className="muted small">source: {r.source}</p>}
      {r.ask && <AskFold r={r} ask={r.ask} />}
      <Section id="records.versions" title={`Versions (${r.versions?.length ?? 1})`} extra={<span className="guide">the owner&apos;s words per version</span>} open>
        <ol className="rec-versions" data-rec-versions>
          {(r.versions ?? []).map((v) => (
            <li key={v.v}>
              <b>v{v.v}</b> · {dd(v.at)} · {v.note ?? ""}{v.by ? ` · by ${v.by.slice(0, 12)}` : ""}
              {v.words ? <div className="small">the owner: {v.words}</div> : <div className="muted small">no owner's words</div>}
              {v.v < (r.versions?.length ?? 1) && <div className="muted small">{v.text.split("\n")[0].slice(0, 200)}</div>}
            </li>
          ))}
        </ol>
      </Section>
      <Section id="records.links" title="Links" extra="supersedes, duplicate-of, applies to" open>
        <ul className="small">
          <li>supersedes: {list(L.supersedes)} · superseded by: {list(L.supersededBy)}</li>
          <li>duplicate of: {L.duplicateOf ? link(L.duplicateOf) : <span className="muted">none</span>} · its duplicates: {list(L.duplicates)}</li>
          {L.retryOf && <li>retry of rejected {link(L.retryOf)}: {L.newReason}</li>}
          <li>applies to: {r.plan ? `plan ${r.plan.slice(0, 8)}${r.step ? " step " + r.step : ""}` : <span className="muted">no plan</span>}
            {(r.files ?? []).length > 0 && <> · files {r.files!.join(", ")}</>}</li>
        </ul>
      </Section>
      <Section id="records.graph" title="Graph" extra={<span className="guide">this record and what links to it</span>} open>
        <RecordGraph r={r} rows={rows} onPick={onPick} />
      </Section>
    </div>
  );
}

type Edge = { to: string; kind: string; label: string };
const EDGE: Record<string, string> = { supersedes: "#c792ea", "superseded by": "#c792ea", "duplicate of": "#f07178", duplicate: "#f07178",
  "retry of": "#f2a65a", "retried by": "#f2a65a", "same plan step": "#5aa9e6", "same source": "#7bd389" };

// A small graph: the record in the middle, every record it links to around it, and the records of the same plan step
// or the same source line nearby (at most 12), each edge coloured by its kind (legend under it).
export function edgesOf(r: Rec, rows: Rec[]): Edge[] {
  const L = r.links ?? {};
  const out: Edge[] = [
    ...(L.supersedes ?? []).map((to) => ({ to, kind: "supersedes", label: "supersedes" })),
    ...(L.supersededBy ?? []).map((to) => ({ to, kind: "superseded by", label: "superseded by" })),
    ...(L.duplicateOf ? [{ to: L.duplicateOf, kind: "duplicate of", label: "duplicate of" }] : []),
    ...(L.duplicates ?? []).map((to) => ({ to, kind: "duplicate", label: "duplicate" })),
    ...(L.retryOf ? [{ to: L.retryOf, kind: "retry of", label: "retry of" }] : []),
  ];
  // the other way: records that point at this one (a retry of it, a duplicate or a successor not yet listed on it)
  for (const x of rows) {
    const X = x.links ?? {};
    if (X.retryOf === r.id) out.push({ to: x.id, kind: "retried by", label: `retried by (${X.newReason ?? "new reason"})` });
    if (X.duplicateOf === r.id && !(L.duplicates ?? []).includes(x.id)) out.push({ to: x.id, kind: "duplicate", label: "duplicate" });
    if ((X.supersedes ?? []).includes(r.id) && !(L.supersededBy ?? []).includes(x.id)) out.push({ to: x.id, kind: "superseded by", label: "superseded by" });
  }
  const seen = new Set([r.id, ...out.map((e) => e.to)]);
  if (r.plan) for (const x of rows) if (!seen.has(x.id) && x.plan === r.plan && (x.step ?? "") === (r.step ?? "")) (seen.add(x.id), out.push({ to: x.id, kind: "same plan step", label: "same plan step" }));
  const src = (r.source ?? "").split(":").slice(0, -1).join(":");
  if (src && out.length < 8) for (const x of rows) if (!seen.has(x.id) && (x.source ?? "").startsWith(src + ":") && Math.abs(x.n - r.n) <= 2 && x.type === r.type) (seen.add(x.id), out.push({ to: x.id, kind: "same source", label: "same log, next row" }));
  return out.slice(0, 12);
}

function RecordGraph({ r, rows, onPick }: { r: Rec; rows: Rec[]; onPick: (id: string) => void }) {
  const edges = edgesOf(r, rows);
  const byId = new Map(rows.map((x) => [x.id, x]));
  const W = 640, H = 360, cx = W / 2, cy = H / 2, R = 130;
  const kinds = [...new Set(edges.map((e) => e.kind))];
  return (
    <div data-rec-graph>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ maxWidth: W }} role="img" aria-label={`graph of ${r.id}`}>
        {edges.map((e, i) => {
          const a = (2 * Math.PI * i) / Math.max(1, edges.length) - Math.PI / 2;
          const x = cx + R * 1.6 * Math.cos(a), y = cy + R * Math.sin(a);
          const t = byId.get(e.to);
          return (
            <g key={e.to} onClick={() => onPick(e.to)} style={{ cursor: "pointer" }}>
              <line x1={cx} y1={cy} x2={x} y2={y} stroke={EDGE[e.kind]} strokeWidth={2} />
              <circle cx={x} cy={y} r={22} fill="#1a1a1a" stroke={color(t?.type ?? "")} strokeWidth={3} />
              <text x={x} y={y + 4} textAnchor="middle" fontSize={11} fill="currentColor">{e.to}</text>
              <title>{e.label}: {t?.title ?? e.to}</title>
            </g>
          );
        })}
        <circle cx={cx} cy={cy} r={30} fill="#1a1a1a" stroke={color(r.type)} strokeWidth={4} />
        <text x={cx} y={cy + 4} textAnchor="middle" fontSize={12} fontWeight="bold" fill="currentColor">{r.id}</text>
      </svg>
      <p className="small">
        {edges.length === 0 ? <span className="muted">No links yet: this record stands alone.</span> : <>{edges.length} links · </>}
        {kinds.map((k) => <span key={k} style={{ color: EDGE[k], marginRight: 12 }}>━ {k} ({edges.filter((e) => e.kind === k).length})</span>)}
        {REC_TYPES.map((t) => <span key={t.id} style={{ color: t.color, marginRight: 10 }}>○ {t.id} {t.name}</span>)}
      </p>
      <p className="muted small guide">Lines: how a record links to this one. Rings: the record's type. Click a ring to open it.</p>
    </div>
  );
}

function HumanCopy({ rows }: { rows: Rec[] }) {
  const areas = [...new Set(rows.map((r) => r.area ?? "general"))].sort();
  const [area, setArea] = useState("");
  // one copy per box that keeps its own records (the owner, 2026-12-02: "Build all three")
  const [all, setAll] = useState<FromBox<{ text: string }>[] | string | null>(null);
  const make = () => boxes().then((list) => bridgePostEach<{ text: string }>("/text", { recordsCopy: area }, list)).then(setAll, (e) => setAll(String((e as Error).message ?? e)));
  return (
    <Section id="records.copy" title="Human copy" extra="one page per area and box, made from the records, like rules-review.md" open={false}>
      <select value={area} onChange={(e) => setArea(e.target.value)}>
        <option value="">all areas</option>
        {areas.map((a) => <option key={a} value={a}>{a}</option>)}
      </select>{" "}
      <button onClick={make}>Make the copy</button>
      {typeof all === "string" && <p className="bad small">{all}</p>}
      {Array.isArray(all) && all.map(({ box, got, error }) => (
        <Section key={box} id={`records.copy.${box}`} title={box} extra={got ? area || "all areas" : "no answer"}>
          {got ? <div data-human-copy={box}><Md text={got.text} cwd="" /></div> : <p className="bad small" data-human-copy={box}>{error}</p>}
        </Section>
      ))}
    </Section>
  );
}

// One page per việc (the owner, 2026-12-15: "Trang theo việc sinh từ records": "làm"): every record about it, found by
// meaning and words, with its chain (replaced, replaced by, retries), grouped decided, rejected, replaced, open, accepted,
// lessons, findings, so an old option is not brought back (bridge records.py topic_page).
function TopicPage({ rows }: { rows: Rec[] }) {
  const areas = [...new Set(rows.map((r) => r.area ?? "general"))].sort();
  const [about, setAbout] = useState("");
  const [area, setArea] = useState("");
  const [all, setAll] = useState<FromBox<{ text: string }>[] | string | null>(null);
  const [busy, setBusy] = useState(false);
  const make = () => {
    if (!about.trim()) return;
    setBusy(true);
    boxes().then((list) => bridgePostEach<{ text: string }>("/text", { recordsTopic: about, area }, list))
      .then(setAll, (e) => setAll(String((e as Error).message ?? e))).finally(() => setBusy(false));
  };
  const n = Array.isArray(all) ? all.filter((a) => a.got).length : 0;
  return (
    <Section id="records.topic" title={`Page per việc (${n})`} extra={<span className="guide">every record about one việc: decided, rejected, replaced, open</span>} open={false}>
      <div className="local-search">
        <input value={about} placeholder="A việc in a few words" onChange={(e) => setAbout(e.target.value)} onKeyDown={(e) => e.key === "Enter" && make()} />
        <select value={area} onChange={(e) => setArea(e.target.value)} title="Area">
          <option value="">every area</option>
          {areas.map((a) => <option key={a} value={a}>{a}</option>)}
        </select>
        <button disabled={busy || !about.trim()} onClick={make}>{busy ? "Making" : "Make the page"}</button>
      </div>
      {typeof all === "string" && <p className="bad small">{all}</p>}
      {Array.isArray(all) && all.map(({ box, got, error }) => (
        <Section key={box} id={`records.topic.${box}`} title={box} extra={got ? about : "no answer"}>
          {got ? <div data-topic-page={box}><Md text={got.text} cwd="" /></div> : <p className="bad small" data-topic-page={box}>{error}</p>}
        </Section>
      ))}
    </Section>
  );
}
