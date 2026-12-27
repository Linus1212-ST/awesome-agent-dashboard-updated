import { useEffect, useMemo, useRef, useState } from "react";
import { type Field, type Picks, type View, countsOf, hintsOf, hitsOf, loadPicks, loadViews, pickedCount, pickedIn, savePicks, saveViews, takeTyped, toggle, valuesOf, wordsOf } from "./filter";

// The list filter as drawn (the rules: filter.ts). The owner, 2026-12-28: "create the dynamic multi select filter so I
// can filter and see what I want to see, try to extent the filter the most you can so I can pick the most flexible I
// need"; his pick on the preview: "A + C. Filter button and typed": one Filter button with a panel of every field, and
// the search box of the list also takes field words (project:dashboard,choinao -status:done).

export type FilterState = {
  id: string; picks: Picks; setPicks: (p: Picks) => void; q: string; setQ: (q: string) => void;
  open: boolean; setOpen: (o: boolean) => void; n: number; setN: (n: number) => void; active: boolean; count: number;
};
// One list's filter: its picks are kept in this browser (his pick "In this browser") and come back on the next visit.
export function useListFilter(id: string): FilterState {
  const [picks, setP] = useState<Picks>(() => loadPicks(id));
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [n, setN] = useState(10);
  const setPicks = (p: Picks) => { setP(p); savePicks(id, p); setN(10); };
  const count = pickedCount(picks);
  return { id, picks, setPicks, q, setQ: (v: string) => { setQ(v); setN(10); }, open, setOpen, n, setN, active: count > 0, count };
}
// The rows that pass: the picks, and the plain words of the text when the list gives its rows' text.
export function useHits<R>(rows: R[] | null | undefined, fields: Field<R>[], f: FilterState, text?: (r: R) => string, q = f.q): R[] | null {
  return useMemo(() => (rows ? hitsOf(rows, fields, f.picks, text ? wordsOf(q, fields) : [], text) : null), [rows, fields, f.picks, q, text]);
}
// For a search box the list already has: its new text goes through this; a finished field word becomes a pick and
// leaves the text.
export function typedInto<R>(f: FilterState, fields: Field<R>[], rows: R[] | null | undefined, enter = false) {
  return (text: string): string => {
    const got = rows ? takeTyped(text, f.picks, fields, (key) => [...countsOf(rows, fields, {}, key).keys()], enter) : null;
    if (!got) return text;
    f.setPicks(got.picks);
    return got.q;
  };
}

function Values<R>({ field, rows, fields, f, words, text }: { field: Field<R>; rows: R[]; fields: Field<R>[]; f: FilterState; words: string[]; text?: (r: R) => string }) {
  const [find, setFind] = useState("");
  const counts = useMemo(() => countsOf(rows, fields, f.picks, field.key, words, text), [rows, fields, f.picks, field, words, text]);
  const pick = f.picks[field.key];
  const name = (v: string) => (field.name ? field.name(v) : v);
  const all = valuesOf(field, counts, pick);
  const shown = find.trim() ? all.filter((v) => name(v).toLowerCase().includes(find.trim().toLowerCase())) : all;
  const box = useRef<HTMLDivElement>(null);
  // Up and Down walk the values and stop at the first and the last one
  const keys = (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    const bs = [...(box.current?.querySelectorAll<HTMLElement>(".lf-val") ?? [])], at = bs.indexOf(document.activeElement as HTMLElement);
    e.preventDefault();
    if (e.key === "ArrowDown") bs[Math.min(at + 1, bs.length - 1)]?.focus();
    else if (at <= 0) box.current?.querySelector<HTMLElement>(".lf-find")?.focus();
    else bs[at - 1]?.focus();
  };
  return (
    <div ref={box} onKeyDown={keys}>
      {all.length > 8 && <input type="search" className="lf-find" value={find} onChange={(e) => setFind(e.target.value)} placeholder={`Find in ${all.length} values`} aria-label={`Find in the ${all.length} values of ${field.label}`} />}
      <div className="lf-vals">
        {shown.map((v) => {
          const inc = !!pick?.inc.includes(v), exc = !!pick?.exc.includes(v), n = counts.get(v) ?? 0;
          return (
            <div className="lf-vrow" key={v}>
              <button type="button" className={"lf-val" + (inc ? " inc" : exc ? " exc" : "") + (n ? "" : " zero")} aria-pressed={inc} onClick={() => f.setPicks(toggle(f.picks, field.key, v, "inc"))}>
                <span className="lf-tick" aria-hidden="true">{exc ? "−" : "✓"}</span><span className="lf-name">{name(v)}</span><span className="lf-n">{n.toLocaleString("en")}</span>
              </button>
              <button type="button" className={exc ? "lf-not on" : "lf-not"} aria-pressed={exc} title={`Leave out ${name(v)}`} aria-label={`Leave out ${field.label} ${name(v)}`} onClick={() => f.setPicks(toggle(f.picks, field.key, v, "exc"))}>not</button>
            </div>
          );
        })}
        {!shown.length && <p className="muted small">No value holds these letters.</p>}
      </div>
    </div>
  );
}

type Props<R> = {
  f: FilterState; fields: Field<R>[]; rows: R[] | null | undefined; what: string; // what: "sessions", "runs"
  text?: (r: R) => string; // the row's text for the plain words of the box
  box?: boolean; // the filter draws its own search box (a list with none of its own)
  q?: string; onQ?: (q: string) => void; // a list with its own search box: its text, for the hints and the typed words
  error?: string; loading?: boolean; count?: boolean; note?: string;
};
export function ListFilter<R>({ f, fields, rows, what, text, box = false, q, onQ, error, loading, count = true, note }: Props<R>) {
  const [views, setViews] = useState<View[]>(() => loadViews(f.id));
  const [naming, setNaming] = useState<string | null>(null);
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const btn = useRef<HTMLButtonElement>(null);
  const own = useRef<HTMLInputElement>(null);
  const boxText = box ? f.q : q ?? "";
  const setBox = box ? f.setQ : onQ ?? (() => undefined);
  const words = useMemo(() => (text ? wordsOf(boxText, fields) : []), [boxText, fields, text]);
  const hits = useMemo(() => (rows && count ? hitsOf(rows, fields, f.picks, words, text).length : 0), [rows, fields, f.picks, words, text, count]);
  const hints = useMemo(() => hintsOf(boxText, fields, (key) => (rows ? countsOf(rows, fields, f.picks, key) : new Map())), [boxText, rows, fields, f.picks]);
  const take = typedInto(f, fields, rows);
  // every fold's header carries its count: how many values the field has in these rows
  const sizes = useMemo(() => new Map(fields.map((fd) => [fd.key, rows ? new Set(rows.flatMap((r) => fd.of(r))).size : 0])), [fields, rows]);
  // a field word finished before the rows came (the first word typed starts their read), or typed in a box of the
  // list's own: it becomes a pick as soon as the rows are here
  useEffect(() => {
    if (!rows || !boxText.includes(":")) return;
    const rest = typedInto(f, fields, rows)(boxText);
    if (rest !== boxText) setBox(rest);
  }, [rows, boxText]); // eslint-disable-line react-hooks/exhaustive-deps
  const close = () => { f.setOpen(false); btn.current?.focus(); };
  useEffect(() => { if (naming !== null) document.getElementById(`lf-name-${f.id}`)?.focus(); }, [naming, f.id]);
  const lastWord = (to: string) => { const ws = boxText.split(/\s+/); ws.pop(); setBox([...ws, to].join(" ")); own.current?.focus(); };
  const save = () => {
    const name = (naming ?? "").trim();
    if (!name) return;
    const next = [...views.filter((v) => v.name !== name), { name, picks: f.picks }];
    setViews(next); saveViews(f.id, next); setNaming(null);
  };
  const chips = fields.flatMap((fd) => (["inc", "exc"] as const).flatMap((kind) => (f.picks[fd.key]?.[kind] ?? []).map((v) => ({ fd, kind, v }))));
  return (
    <div className="lf" data-filter={f.id} onKeyDown={(e) => { if (e.key === "Escape" && f.open) { e.preventDefault(); e.stopPropagation(); close(); } }}>
      <div className="lf-bar">
        {box && <input ref={own} type="search" className="lf-q" value={f.q} placeholder={`Search, or ${fields[0]?.key}:`} aria-label={`Search ${what}, or type a field word like ${fields[0]?.key}:`}
          onChange={(e) => f.setQ(take(e.target.value))} onKeyDown={(e) => { if (e.key === "Enter") f.setQ(typedInto(f, fields, rows, true)(f.q)); }} />}
        <button type="button" ref={btn} className={f.active ? "lf-btn on" : "lf-btn"} aria-expanded={f.open} onClick={() => f.setOpen(!f.open)}>
          Filter{f.active ? ` · ${f.count}` : ""} <span aria-hidden="true">{f.open ? "▴" : "▾"}</span>
        </button>
      </div>
      {hints.length > 0 && (
        <div className="lf-hints">
          {hints.map((h) => h.kind === "unknown" ? <span key="unknown" className="muted small">This list has no field “{h.word}”. Its fields:</span>
            : h.kind === "field" ? <button type="button" key={h.field} className="chip lf-plain" title={h.label} onClick={() => lastWord((h.not ? "-" : "") + h.field + ":")}>{h.not ? "-" : ""}{h.field}:</button>
            : <button type="button" key={h.v} className={h.not ? "chip lf-out" : "chip"} onClick={() => { f.setPicks(toggle(f.picks, h.field, h.v, h.not ? "exc" : "inc")); const ws = boxText.split(/\s+/); ws.pop(); setBox(ws.length ? ws.join(" ") + " " : ""); own.current?.focus(); }}>{h.name} <span className="muted">{h.n.toLocaleString("en")}</span></button>)}
        </div>
      )}
      {f.open && (
        <div className="lf-panel" role="group" aria-label={`Filter ${what}`}>
          {error ? <p className="bad small" role="alert">{error}</p> : !rows ? <p className="muted small">{loading === false ? "No rows to filter." : "loading the rows to filter"}</p> : (
            <div className="lf-cols">
              {fields.map((fd) => {
                const n = pickedIn(f.picks[fd.key]), isOpen = open[fd.key] ?? (!!fd.main || n > 0);
                return (
                  <details className="lf-field" key={fd.key} open={isOpen} onToggle={(e) => { const o = (e.target as HTMLDetailsElement).open; if (o !== isOpen) setOpen((x) => ({ ...x, [fd.key]: o })); }}>
                    <summary><span>{fd.label}</span><span className="lf-size">{sizes.get(fd.key)}</span>{n > 0 && <span className="lf-picked">{n} picked</span>}</summary>
                    {isOpen && <Values field={fd} rows={rows} fields={fields} f={f} words={words} text={text} />}
                  </details>
                );
              })}
            </div>
          )}
          <p className="muted small lf-help">Ticks in one field: any of them. Fields together: all of them. “not” leaves a value out. Typed: {fields[0]?.key}:name,name -{fields[1]?.key ?? fields[0]?.key}:name</p>
        </div>
      )}
      {(chips.length > 0 || views.length > 0) && (
        <div className="lf-chips">
          {chips.map(({ fd, kind, v }) => (
            <button type="button" key={fd.key + kind + v} className={kind === "exc" ? "chip lf-out" : "chip on"} title="Take this pick off" onClick={() => f.setPicks(toggle(f.picks, fd.key, v, kind))}>
              {kind === "exc" ? "not " : ""}{fd.label}: {fd.name ? fd.name(v) : v} <span aria-hidden="true">×</span>
            </button>
          ))}
          {chips.length > 0 && <button type="button" className="chip lf-plain" onClick={() => f.setPicks({})}>Clear all</button>}
          {chips.length > 0 && naming === null && <button type="button" className="chip lf-view" onClick={() => setNaming("")}>Save as a view</button>}
          {naming !== null && (
            <span className="lf-save">
              <input id={`lf-name-${f.id}`} value={naming} onChange={(e) => setNaming(e.target.value)} placeholder="Name of the view" aria-label="Name of the view"
                onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); save(); } else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); setNaming(null); } }} />
              <button type="button" className="chip lf-view" disabled={!naming.trim()} onClick={save}>Save</button>
              <button type="button" className="chip lf-plain" onClick={() => setNaming(null)}>Cancel</button>
            </span>
          )}
          {views.map((v) => (
            <span className="lf-viewrow" key={v.name}>
              <button type="button" className="chip lf-view" title={`Use the view ${v.name}`} onClick={() => f.setPicks(v.picks)}>★ {v.name}</button>
              <button type="button" className="chip lf-plain" title={`Delete the view ${v.name}`} aria-label={`Delete the view ${v.name}`} onClick={() => { const next = views.filter((x) => x.name !== v.name); setViews(next); saveViews(f.id, next); }}>×</button>
            </span>
          ))}
        </div>
      )}
      {f.active && error && !f.open && <p className="bad small" role="alert">{error}</p>}
      {count && rows && (f.active || words.length > 0) && <p className="small lf-count"><b>{hits.toLocaleString("en")}</b> of {rows.length.toLocaleString("en")} {what} pass the filter{note ? ` · ${note}` : ""}</p>}
    </div>
  );
}

// The end of a filtered list: the next 10 of the rows that pass, by a press (the rows are already here; nothing loads
// by itself, so the view never moves).
export function FilterMore({ f, total, what }: { f: FilterState; total: number; what: string }) {
  if (total <= f.n) return null;
  return <button type="button" className="load-more-btn lf-more" onClick={() => f.setN(f.n + 10)}>Load 10 more {what} ({(total - f.n).toLocaleString("en")} left)</button>;
}
