// The list filter's rules, with no drawing (ListFilter.tsx draws them; filterFields.ts names each list's fields).
// The owner, 2026-12-28: "in session and run and all list view where has search feature need to have filter feature
// too", "like in session I want filter by projects", "create the dynamic multi select filter so I can filter and see
// what I want to see, try to extent the filter the most you can so I can pick the most flexible I need".
// His picks on the preview (review d0f973cd): "A + C. Filter button and typed", "Build these fields", "In this browser".
//
// The rules: a field holds the values ticked in it; a row passes a field when it has one of the ticked values (or) and
// none of the values left out (not); a row passes the filter when it passes every field (and). A value's count is the
// rows it would give with the other fields' picks kept.

export type Field<R> = {
  key: string; // the word typed in the search box (project:), letters and digits only
  label: string;
  main?: boolean; // open in the panel from the start
  of: (r: R) => string[]; // the row's values in this field (a session has several models)
  name?: (v: string) => string; // the value as shown (a project's name for its id)
  order?: string[]; // values with a fixed order (today, last 7 days); the rest go by count
};
export type Pick = { inc: string[]; exc: string[] };
export type Picks = Record<string, Pick>;
export type View = { name: string; picks: Picks };

export const NONE = "none";
export const val = (v: unknown, none = NONE): string => (v === undefined || v === null || v === "" || v === false ? none : v === true ? "yes" : String(v));
export const yesNo = (v: unknown): string => (v ? "yes" : "no");

export const WHEN = ["today", "last 7 days", "last 30 days", "older than 30 days", "no date"];
export function when(iso?: string | null, now = Date.now()): string {
  const t = iso ? Date.parse(iso) : NaN;
  if (Number.isNaN(t)) return WHEN[4];
  const days = (now - t) / 86400000;
  return days < 1 ? WHEN[0] : days < 7 ? WHEN[1] : days < 30 ? WHEN[2] : WHEN[3];
}
export const COST = ["$0", "under $1", "$1 to $10", "$10 to $50", "over $50"];
export function costOf(c?: number | null): string {
  const n = c ?? 0;
  return n <= 0 ? COST[0] : n < 1 ? COST[1] : n < 10 ? COST[2] : n < 50 ? COST[3] : COST[4];
}

export const pickedIn = (p?: Pick): number => (p ? p.inc.length + p.exc.length : 0);
export const pickedCount = (picks: Picks): number => Object.values(picks).reduce((n, p) => n + pickedIn(p), 0);

// one value ticked (inc) or left out (exc): a second press takes it off; a value is never in both
export function toggle(picks: Picks, key: string, v: string, kind: "inc" | "exc"): Picks {
  const p = picks[key] ?? { inc: [], exc: [] };
  const other = kind === "inc" ? "exc" : "inc";
  const next: Pick = { ...p, [kind]: p[kind].includes(v) ? p[kind].filter((x) => x !== v) : [...p[kind], v], [other]: p[other].filter((x) => x !== v) } as Pick;
  const out = { ...picks, [key]: next };
  if (!pickedIn(next)) delete out[key];
  return out;
}

export function passes<R>(r: R, fields: Field<R>[], picks: Picks, skip = ""): boolean {
  for (const f of fields) {
    const p = picks[f.key];
    if (!p || f.key === skip || !pickedIn(p)) continue;
    const vs = f.of(r);
    if (p.exc.length && vs.some((v) => p.exc.includes(v))) return false;
    if (p.inc.length && !vs.some((v) => p.inc.includes(v))) return false;
  }
  return true;
}

export const norm = (s: string): string => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/[^a-z0-9$]/g, "");
const fieldOf = <R,>(fields: Field<R>[], word: string): Field<R> | undefined => {
  const w = norm(word);
  return w ? fields.find((f) => f.key === w) ?? fields.find((f) => f.key.startsWith(w)) : undefined;
};
const TOKEN = /^(-?)([^:\s]+):(.*)$/;

// the plain words of a search text: a word that names a field (project:dash) is the filter's, never a title word
export function wordsOf<R>(q: string, fields: Field<R>[]): string[] {
  return q.toLowerCase().split(/\s+/).filter((w) => { const m = TOKEN.exec(w); return w && !(m && fieldOf(fields, m[2])); });
}
export const textPass = (text: string, words: string[]): boolean => { const t = text.toLowerCase(); return words.every((w) => t.includes(w)); };

export function hitsOf<R>(rows: R[], fields: Field<R>[], picks: Picks, words: string[] = [], text?: (r: R) => string): R[] {
  return rows.filter((r) => passes(r, fields, picks) && (!words.length || !text || textPass(text(r), words)));
}

// every value of a field with its count: the rows that pass the other fields and the words
export function countsOf<R>(rows: R[], fields: Field<R>[], picks: Picks, key: string, words: string[] = [], text?: (r: R) => string): Map<string, number> {
  const f = fields.find((x) => x.key === key);
  const out = new Map<string, number>();
  if (!f) return out;
  for (const r of rows) {
    const ok = passes(r, fields, picks, key) && (!words.length || !text || textPass(text(r), words));
    for (const v of f.of(r)) out.set(v, (out.get(v) ?? 0) + (ok ? 1 : 0));
  }
  for (const v of [...(picks[key]?.inc ?? []), ...(picks[key]?.exc ?? [])]) if (!out.has(v)) out.set(v, 0); // a pick no row holds now still shows
  return out;
}

// the values of a field as the panel lists them: picked first, then the fixed order, then the most rows
export function valuesOf<R>(f: Field<R>, counts: Map<string, number>, pick?: Pick): string[] {
  const state = (v: string) => (pick?.inc.includes(v) ? 0 : pick?.exc.includes(v) ? 1 : 2);
  const fixed = (v: string) => { const i = f.order ? f.order.indexOf(v) : -1; return i < 0 ? 999 : i; };
  const name = (v: string) => (f.name ? f.name(v) : v);
  return [...counts.keys()].sort((a, b) => state(a) - state(b) || fixed(a) - fixed(b) || (counts.get(b) ?? 0) - (counts.get(a) ?? 0) || name(a).localeCompare(name(b)));
}

// Typed in the search box (his pick C): project:dashboard,choinao -status:done. A field word, a colon, values split by
// commas; a minus in front leaves the values out. A value is found by its shown name: the whole name first, else the
// first name that holds the letters. done: every field word found its values, so the text can turn into picks.
export type Typed = { adds: { key: string; v: string; kind: "inc" | "exc" }[]; rest: string; done: boolean };
export function typed<R>(q: string, fields: Field<R>[], values: (key: string) => string[]): Typed {
  const adds: Typed["adds"] = [];
  let done = true;
  const rest = q.split(/\s+/).filter((w) => {
    const m = TOKEN.exec(w);
    const f = m ? fieldOf(fields, m[2]) : undefined;
    if (!m || !f) return !!w;
    const all = values(f.key), name = (v: string) => norm(f.name ? f.name(v) : v);
    const parts = m[3].split(",").filter(Boolean);
    if (!parts.length) done = false;
    for (const part of parts) {
      const p = norm(part);
      const v = all.find((x) => name(x) === p) ?? all.find((x) => p && name(x).includes(p));
      if (v === undefined) done = false;
      else adds.push({ key: f.key, v, kind: m[1] ? "exc" : "inc" });
    }
    return false;
  });
  return { adds, rest: rest.join(" "), done };
}
// a finished text (it ends with a space, or Enter was pressed) turns its field words into picks; null: nothing to take
export function takeTyped<R>(q: string, picks: Picks, fields: Field<R>[], values: (key: string) => string[], enter = false): { q: string; picks: Picks } | null {
  if (!enter && !/\s$/.test(q)) return null;
  const t = typed(q, fields, values);
  if (!t.adds.length || !t.done) return null;
  let next = picks;
  for (const a of t.adds) if (!next[a.key]?.[a.kind].includes(a.v)) next = toggle(next, a.key, a.v, a.kind);
  return { q: t.rest ? t.rest + " " : "", picks: next };
}

// what the search box offers while a field word is typed: the fields whose word starts with the letters, or the values
// of the field before the colon. Nothing for a plain word of fewer than 2 letters, so a title search shows no hints.
export type Hint = { kind: "field"; field: string; label: string; not: boolean } | { kind: "value"; field: string; v: string; name: string; n: number; not: boolean } | { kind: "unknown"; word: string };
export function hintsOf<R>(q: string, fields: Field<R>[], counts: (key: string) => Map<string, number>, max = 12): Hint[] {
  const last = q.split(/\s+/).pop() ?? "";
  const m = /^(-?)([^:\s]*)(:?)(.*)$/.exec(last);
  if (!m || (!m[3] && norm(m[2]).length < 2)) return [];
  const not = !!m[1];
  if (!m[3]) return fields.filter((f) => f.key.startsWith(norm(m[2]))).map((f) => ({ kind: "field", field: f.key, label: f.label, not }));
  const f = fieldOf(fields, m[2]);
  if (!f) return [{ kind: "unknown", word: m[2] }, ...fields.map((x) => ({ kind: "field" as const, field: x.key, label: x.label, not }))];
  const c = counts(f.key), part = norm(m[4].split(",").pop() ?? ""), name = (v: string) => (f.name ? f.name(v) : v);
  return valuesOf(f, c).filter((v) => norm(name(v)).includes(part)).slice(0, max).map((v) => ({ kind: "value", field: f.key, v, name: name(v), n: c.get(v) ?? 0, not }));
}

// kept in this browser (his pick): the last filter of each list and its saved views
const LAST = "aad.filter.", VIEWS = "aad.filterViews.";
const read = <T,>(key: string, none: T): T => { try { const v = JSON.parse(localStorage.getItem(key) ?? "null"); return v && typeof v === "object" ? (v as T) : none; } catch { return none; } };
const write = (key: string, v: unknown) => { try { localStorage.setItem(key, JSON.stringify(v)); } catch { /* a browser with no storage: the filter lives until the page closes */ } };
const clean = (p: unknown): Picks => {
  const out: Picks = {};
  if (p && typeof p === "object") for (const [k, v] of Object.entries(p as Record<string, Partial<Pick>>)) {
    const inc = Array.isArray(v?.inc) ? v.inc.filter((x) => typeof x === "string") : [], exc = Array.isArray(v?.exc) ? v.exc.filter((x) => typeof x === "string") : [];
    if (inc.length + exc.length) out[k] = { inc, exc };
  }
  return out;
};
export const loadPicks = (id: string): Picks => clean(read(LAST + id, {}));
export const savePicks = (id: string, picks: Picks) => write(LAST + id, picks);
export const loadViews = (id: string): View[] => { const v = read<unknown>(VIEWS + id, []); return Array.isArray(v) ? v.filter((x) => x && typeof x.name === "string").map((x) => ({ name: x.name, picks: clean(x.picks) })) : []; };
export const saveViews = (id: string, views: View[]) => write(VIEWS + id, views);
