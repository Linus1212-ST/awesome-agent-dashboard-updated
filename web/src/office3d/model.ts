// The Office model on real records (plan 0fc31c73 s3, s7, s9). The owner's mapping, 2026-12-16: "each building is a
// project, each floor is a plan, each session divided by the lead session will have its role, each run is an attempt or
// a step." Roles: "the avatar will be at least 5 roles: Product Owner (PO), Dev (Fullstack Engineer), Database
// Administrator (DBA), Tester (QA), Leader (Planner)"; "I only want the avatar as roles not run".
import type { Beat, InboxItem, OfficeRole, Plan, PlanStep, Project, Run, Session } from "../data";
import type { FreeSess } from "./freeWalk";
import { XP_LEVEL, buildPlan, level, xpAt } from "../office";

export type Role = "PO" | "Leader" | "Dev" | "DBA" | "QA";
export const ROLE_LIST: Role[] = ["PO", "Leader", "Dev", "DBA", "QA"];
export const ROLE_NAME: Record<Role, string> = { PO: "Product Owner", Leader: "Leader (Planner)", Dev: "Dev (Fullstack Engineer)", DBA: "Database Administrator", QA: "Tester" };
export const ROLE_COLOUR: Record<Role, string> = { PO: "#7a4cc2", Leader: "#c2421a", Dev: "#2d6fb0", DBA: "#a8740c", QA: "#1d8f74" };
// project colours in a fixed order that passes the dataviz validator on the cream base (h5, 2026-12-16): CVD 11.8,
// normal sight 20.5; every tower also carries its name, the relief the contrast warning asks for. A 9th project and on
// get the neutral roof, never a repeated or made-up hue.
export const PROJECT_COLOURS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
export const PROJECT_OTHER = "#9c9c9c";
const colourOf = (i: number) => PROJECT_COLOURS[i] ?? PROJECT_OTHER;
const CHECKS = new Set(["evidence", "step_check", "check"]);
export const LIVE = new Set(["new", "waiting", "running", "paused", "stopping"]);
export const STALE_SEC = 6 * 3600; // a run marked running for longer has no session behind it (office.ts STALE_HOURS)

const isRole = (x: unknown): x is Role => typeof x === "string" && (ROLE_LIST as string[]).includes(x);
/** The run's role: a tap on the floor, else the role its lead gave (big job part), else from its job. */
export function roleOf(run: Run, plan: Plan, taps: Record<string, Role>, given: Record<string, Role> = {}): Role {
  const s = run.sessionId ?? "";
  if (s && taps[s]) return taps[s];
  if (isRole(run.role)) return run.role;
  if (s && given[s]) return given[s]; // a later run of a part's session (a message, a continue) keeps the role its lead gave
  if (CHECKS.has(run.action)) return "QA";
  if (s && s === plan.sessionId) return "Leader";
  return "Dev";
}
export const tapsOf = (rows: OfficeRole[] | null) => Object.fromEntries((rows ?? []).filter((r) => isRole(r.role)).map((r) => [r.id, r.role])) as Record<string, Role>;
/** Each run is an attempt or a step: a run on a step is the step, any other run (a message, an ask) is an attempt. */
export const runKind = (r: Run) => (r.stepId || r.answerStep ? "step" : "attempt");
export const runName = (r: Run) => (r.stepId || r.answerStep ? `Step ${r.stepId || r.answerStep}` : "Attempt");
const secs = (iso?: string | null) => { const t = iso ? Date.parse(iso) : NaN; return Number.isFinite(t) ? t / 1000 : null; };
/** A run at work now: live status and started within STALE_SEC. */
export const working = (r: Run, now: number) => LIVE.has(r.status) && (now - (secs(r.startedAt ?? r.createdAt) ?? 0)) < STALE_SEC;
export const isOpen = (x: InboxItem) => x.status === "open";

export type RoleRow = { role: Role; runs: Run[]; now: number; failed: number; wait: number };
/** The floor's roles with their runs (newest first); PO holds what waits for you. */
export function floorRoles(plan: Plan, runs: Run[], waits: number, taps: Record<string, Role>, now: number): RoleRow[] {
  const rows = ROLE_LIST.map((role) => ({ role, runs: [] as Run[], now: 0, failed: 0, wait: role === "PO" ? waits : 0 }));
  const by = Object.fromEntries(rows.map((r) => [r.role, r]));
  const given: Record<string, Role> = {};
  for (const r of runs) if (r.sessionId && isRole(r.role)) given[r.sessionId] = r.role;
  for (const r of runs) {
    if (r.planId !== plan.id || !r.sessionId) continue;
    const row = by[roleOf(r, plan, taps, given)];
    row.runs.push(r);
    if (working(r, now)) row.now++;
    if (r.status === "failed" && (now - (secs(r.endedAt ?? r.createdAt) ?? 0)) < 86400) row.failed++;
  }
  for (const r of rows) r.runs.sort((a, b) => (b.createdAt ?? "").localeCompare(a.createdAt ?? ""));
  return rows;
}

export type PlanXp = { xp: number; week: number; days: string[] };
const day = (t: number) => new Date(t * 1000).toISOString().slice(0, 10);
/** XP of every plan by the Office XP rules (office.ts xpAt: XP only from results you approved). */
export function xpOfPlans(plans: Plan[], steps: PlanStep[], checks: Run[], results: InboxItem[], now: number): Record<string, PlanXp> {
  const out: Record<string, PlanXp> = {};
  for (const plan of plans) {
    const p = buildPlan(plan, [], steps.filter((s) => s.planId === plan.id), checks.filter((c) => c.planId === plan.id), results.filter((r) => r.planId === plan.id), now);
    const sum = (t: number) => Object.values(xpAt(p, t)).reduce((a, r) => a + r.xp, 0);
    const xp = sum(now), days = [...new Set(p.asks.filter((x) => x.ok && x.b !== null).map((x) => day(x.b!)))].sort();
    out[plan.id] = { xp, week: xp - sum(now - 7 * 86400), days };
  }
  return out;
}
/** Ship streak: days in a row, ending today or yesterday, with at least one result you approved. */
export function streak(days: string[], now: number): number {
  const set = new Set(days);
  let d = now, n = 0;
  if (!set.has(day(d))) d -= 86400;
  while (set.has(day(d))) { n++; d -= 86400; }
  return n;
}
export { level, XP_LEVEL };

/** slot: its number among all projects, archived ones counted: its place, its look and its colour stay when another is archived */
export type Tower = { id: string; name: string; colour: string; slot: number; plans: Plan[]; floors: { id: string; working: number; waits: number }[] };
/** One tower per project that is not archived, one floor per plan, newest plan on top; plans with no project go to the default one. */
export function towersOf(projects: Project[], plans: Plan[], runs: Run[], open: InboxItem[], now: number, fallback = "kai"): Tower[] {
  const ids = projects.map((p) => p.id);
  const home = (p: Plan) => (p.project && ids.includes(p.project) ? p.project : ids.includes(fallback) ? fallback : ids[0]);
  return projects.map((pr, i) => {
    const mine = plans.filter((p) => home(p) === pr.id).sort((a, b) => (b.createdAt ?? "").localeCompare(a.createdAt ?? ""));
    return { id: pr.id, name: pr.name || pr.id, colour: colourOf(i), slot: i, plans: mine,
      floors: mine.map((p) => ({ id: p.id, working: runs.filter((r) => r.planId === p.id && working(r, now)).length, waits: open.filter((x) => x.planId === p.id && isOpen(x)).length })) };
  }).filter((t, i) => !projects[i].archivedAt || t.floors.some((f) => f.working > 0)); // an archived house is back while a run works in it
}

// Sessions with no plan (the owner, 2026-12-19: "the office view and galaxy view not having free style session, Add a way to
// display them"; "B. Last 24 hours"): a session active in the last 24 hours that leads no plan and ran no plan's run. Live:
// its heartbeat is under 3 minutes old (the bridge's rule, links.ts LIVE_MS).
export const FREE_HOURS = 24, BEAT_LIVE_SEC = 180;
export function freeOf(sessions: Session[], plans: Plan[], runs: Run[], beats: Beat[], now: number): FreeSess[] {
  const inPlan = new Set<string>();
  for (const p of plans) if (p.sessionId) inPlan.add(p.sessionId);
  for (const r of runs) if (r.planId && r.sessionId) inPlan.add(r.sessionId);
  const beat = new Map<string, number>();
  for (const b of beats) { const t = secs(b.beatAt); const k = b.sessionId ?? b.id; if (t !== null && t > (beat.get(k) ?? 0)) beat.set(k, t); }
  const since = now - FREE_HOURS * 3600;
  return sessions.filter((s) => !inPlan.has(s.id))
    .map((s) => ({ id: s.id, t: (s.title || s.firstPrompt || s.id).split("\n")[0], live: now - (beat.get(s.id) ?? 0) < BEAT_LIVE_SEC, lastAt: s.lastAt, models: Object.keys(s.models ?? {}), cost: s.tokens?.costUsd }))
    .filter((s) => s.live || (secs(s.lastAt) ?? 0) >= since)
    .sort((a, b) => (b.lastAt ?? "").localeCompare(a.lastAt ?? ""));
}
/** a free session's tag words (the tag rule: a callsign and at most 4 title words; the full title is in its card) */
export const freeWords = (t: string) => t.replace(/^(Continue|Answered|Asked back):\s*/i, "").replace(/[^\p{L}\p{N}\s'-]/gu, " ").split(/\s+/).filter(Boolean).slice(0, 4).join(" ");
// Short tag names (the owner, 2026-12-27: "the tags and run/project/plan name display is too narrow and hard to read, shorten
// it and show better tag"; walker pick "A. 3 key words of the title"). The full name stays in the tag's title and card.
const FILL = new Set(["the", "a", "an", "of", "and", "or", "to", "in", "on", "for", "with", "what", "does", "is", "are", "my", "this", "that", "last", "run", "please",
  "check", "it", "at", "by", "from", "now", "need", "i", "we", "you", "when", "because", "why", "how", "which", "there", "still", "not", "can", "will", "be", "have",
  "has", "got", "so", "then", "also", "only", "see", "make", "do", "about", "into", "if", "but", "was", "were"]);
/** a walker's tag: 3 key words of its session title, filler words off, no id ("the tags and run/project/plan name" -> "Tags project plan") */
export const keyWords = (t: string) => { const w = t.replace(/^((Continue|Answered|Asked back):\s*)+/i, "").replace(/[^\p{L}\p{N}\s'-]/gu, " ").split(/\s+/).filter(Boolean);
  const k = w.filter((x) => !FILL.has(x.toLowerCase())); return (k.length ? k : w).slice(0, 3).map((x, i) => (i ? x : x[0].toUpperCase() + x.slice(1))).join(" "); };
/** a house's tag: bracket text off, at most 3 words ("hayaku (desktop avatar)" -> "hayaku") */
export const shortName = (t: string) => t.replace(/\s*\(.*?\)\s*/g, " ").trim().split(/\s+/).slice(0, 3).join(" ") || t;
export const freeSign = (id: string) => id.replace(/[^a-z0-9]/gi, "").slice(0, 4).toUpperCase();
