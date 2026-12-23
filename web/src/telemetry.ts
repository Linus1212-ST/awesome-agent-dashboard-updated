// The numbers of the Report tab and the /rp code (the owner, 2026-12-23: "I want a report page for this, and the /rp
// will report this too."). Pure functions over the run rows, so they are tested without a browser. A run's own numbers
// are its `tel` field, written by the bridge when the run ends (bridge runs.py run_tel, firstchunk.py): tokens by kind,
// model calls, tool calls, the time to its first reply message and to its first streamed chunk.
import { nf } from "./fmt";

export type Tel = {
  inputTokens?: number; outputTokens?: number; cacheReadTokens?: number; cacheWriteTokens?: number;
  modelCalls?: number; toolCalls?: number; firstReplyMs?: number; firstChunkMs?: number;
};
// what the report needs of a run row (data.ts Run has them all)
export type TelRun = {
  id: string; action: string; status: string; startedAt?: string; endedAt?: string; model?: string; costUsd?: number;
  prompt?: string; ownerText?: string; planId?: string; tel?: Tel;
  title?: string; titleMore?: boolean; // a report row from the bridge: the first 400 characters of its text, and whether there is more
};
export type TelRow = {
  id: string; end: string; day: string; title: string; more: boolean; model: string; project: string; status: string; cost: number;
  has: boolean; out: number; inNew: number; cached: number; tools: number; calls: number; reply: number | null; chunk: number | null;
};

const ACTIONS = new Set(["start", "message"]);
const ENDED = new Set(["done", "failed", "stopped", "lost"]);
const pad = (n: number) => String(n).padStart(2, "0");
// the day on this device's clock, "2026-12-23"
export const dayOf = (iso: string) => { const d = new Date(iso); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };
export const whenOf = (iso: string) => { const d = new Date(iso); return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`; };
// the start of the day `days - 1` days before now, on this device's clock: `days` days with today
export function sinceIso(days: number, now = new Date()): string {
  const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - (days - 1));
  return d.toISOString();
}

// the ended start and message runs as report rows, newest first
export function telRows(runs: TelRun[], projectOf: (r: TelRun) => string): TelRow[] {
  return runs.filter((r) => ACTIONS.has(r.action) && ENDED.has(r.status) && r.startedAt && r.endedAt).map((r): TelRow => {
    const t = r.tel;
    return {
      id: r.id, end: r.endedAt!, day: dayOf(r.endedAt!), status: r.status, cost: r.costUsd ?? 0,
      more: r.titleMore === true,
      title: (r.title ?? (r.ownerText || r.prompt || "")).replace(/\s+/g, " ").trim().replace(/^(> ?)+/, "") || "(no text)",
      model: (r.model ?? "?").replace(/^claude-/, ""), project: projectOf(r),
      has: !!t, out: t?.outputTokens ?? 0, inNew: (t?.inputTokens ?? 0) + (t?.cacheWriteTokens ?? 0), cached: t?.cacheReadTokens ?? 0,
      tools: t?.toolCalls ?? 0, calls: t?.modelCalls ?? 0, reply: t?.firstReplyMs ?? null, chunk: t?.firstChunkMs ?? null,
    };
  }).sort((a, b) => (a.end < b.end ? 1 : a.end > b.end ? -1 : 0));
}

export const inDays = (rows: TelRow[], days: number, now = new Date()) => { const from = sinceIso(days, now); return rows.filter((r) => new Date(r.end).toISOString() >= from); };

export function median(a: number[]): number | null {
  if (!a.length) return null;
  const s = [...a].sort((x, y) => x - y), m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}
// the value 9 in 10 are under (p = 0.9)
export function pct(a: number[], p: number): number | null {
  if (!a.length) return null;
  const s = [...a].sort((x, y) => x - y);
  return s[Math.min(s.length - 1, Math.floor(s.length * p))];
}

export type Totals = {
  runs: number; bad: number; noTel: number; out: number; inNew: number; cached: number; tools: number; calls: number; cost: number;
  reply: number | null; replySlow: number | null; replyMax: number | null; replyN: number;
  chunk: number | null; chunkSlow: number | null; chunkN: number;
};
export function totals(rows: TelRow[]): Totals {
  const sum = (k: "out" | "inNew" | "cached" | "tools" | "calls" | "cost") => rows.reduce((t, r) => t + r[k], 0);
  const rep = rows.filter((r) => r.reply != null).map((r) => r.reply!), chk = rows.filter((r) => r.chunk != null).map((r) => r.chunk!);
  return {
    runs: rows.length, bad: rows.filter((r) => r.status === "failed" || r.status === "lost").length, noTel: rows.filter((r) => !r.has).length,
    out: sum("out"), inNew: sum("inNew"), cached: sum("cached"), tools: sum("tools"), calls: sum("calls"), cost: sum("cost"),
    reply: median(rep), replySlow: pct(rep, 0.9), replyMax: rep.length ? Math.max(...rep) : null, replyN: rep.length,
    chunk: median(chk), chunkSlow: pct(chk, 0.9), chunkN: chk.length,
  };
}

export type Group = { key: string } & Totals;
// rows grouped by day (oldest first), or by project or model (most tokens out first)
export function groupBy(rows: TelRow[], key: "day" | "project" | "model"): Group[] {
  const m = new Map<string, TelRow[]>();
  for (const r of rows) m.set(r[key], [...(m.get(r[key]) ?? []), r]);
  const out = [...m.entries()].map(([k, a]) => ({ key: k, ...totals(a) }));
  return key === "day" ? out.sort((a, b) => (a.key < b.key ? -1 : 1)) : out.sort((a, b) => b.out - a.out || (a.key < b.key ? -1 : 1));
}

export function find(rows: TelRow[], f: { q?: string; project?: string; model?: string; status?: string }): TelRow[] {
  const q = (f.q ?? "").trim().toLowerCase();
  return rows.filter((r) => (!f.project || r.project === f.project) && (!f.model || r.model === f.model) && (!f.status || r.status === f.status)
    && (!q || `${r.title} ${r.id} ${r.project} ${r.model}`.toLowerCase().includes(q)));
}

export const tok = (n: number) => n >= 1e9 ? (n / 1e9).toFixed(2) + "B" : n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : n >= 1e4 ? Math.round(n / 1e3) + "k" : n >= 1e3 ? (n / 1e3).toFixed(1) + "k" : String(Math.round(n));
export const secs = (ms: number | null | undefined) => ms == null ? "no data" : ms >= 60000 ? (ms / 60000).toFixed(1) + " min" : (ms / 1000).toFixed(1) + " s";
export const money = (n: number) => "$" + nf(n, { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// the three rows of /rp: today, the last 7 days, the last 14 days
export type RpRow = { id: string; label: string; value: string; sub: string };
export function rpRows(rows: TelRow[], now = new Date()): RpRow[] {
  return ([["Today", 1], ["Last 7 days", 7], ["Last 14 days", 14]] as const).map(([name, days]) => {
    const t = totals(inDays(rows, days, now));
    return {
      id: `rp-${days}`, label: `${name}: ${nf(t.runs)} runs · ${tok(t.out)} tokens out`, value: money(t.cost),
      sub: `in new ${tok(t.inNew)} · cached ${tok(t.cached)} · ${tok(t.tools)} tool calls · first reply ${secs(t.reply)}`
        + (t.replySlow != null ? ` (slow 1 in 10: ${secs(t.replySlow)})` : "")
        + ` · first chunk ${t.chunkN ? secs(t.chunk) : "no data yet"} · ${t.bad} failed or lost`,
    };
  });
}
export function rpFacts(rows: TelRow[], now = new Date()): string {
  const slow = inDays(rows, 1, now).filter((r) => r.reply != null).sort((a, b) => b.reply! - a.reply!)[0];
  return [
    slow ? `- Slowest first reply today: ${secs(slow.reply)}, "${slow.title}"` : "",
    "- Read from the run rows on the bridge; nothing leaves the dashboard",
    "- Enter opens the Report tab",
  ].filter(Boolean).join("\n");
}
