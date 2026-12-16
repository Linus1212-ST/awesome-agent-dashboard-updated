// The Office model on real records (plan 0fc31c73 s3, s7, s9). The owner's mapping, 2026-12-16: "each building is a
// project, each floor is a plan, each session divided by the lead session will have its role, each run is an attempt or
// a step." Roles: "the avatar will be at least 5 roles: Product Owner (PO), Dev (Fullstack Engineer), Database
// Administrator (DBA), Tester (QA), Leader (Planner)"; "I only want the avatar as roles not run".
import type { InboxItem, OfficeRole, Plan, PlanStep, Project, Run } from "../data";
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

export type Tower = { id: string; name: string; colour: string; plans: Plan[]; floors: { id: string; working: number; waits: number }[] };
/** One tower per project, one floor per plan, newest plan on top; plans with no project go to the default one. */
export function towersOf(projects: Project[], plans: Plan[], runs: Run[], open: InboxItem[], now: number, fallback = "kai"): Tower[] {
  const ids = projects.map((p) => p.id);
  const home = (p: Plan) => (p.project && ids.includes(p.project) ? p.project : ids.includes(fallback) ? fallback : ids[0]);
  return projects.map((pr, i) => {
    const mine = plans.filter((p) => home(p) === pr.id).sort((a, b) => (b.createdAt ?? "").localeCompare(a.createdAt ?? ""));
    return { id: pr.id, name: pr.name || pr.id, colour: colourOf(i), plans: mine,
      floors: mine.map((p) => ({ id: p.id, working: runs.filter((r) => r.planId === p.id && working(r, now)).length, waits: open.filter((x) => x.planId === p.id && isOpen(x)).length })) };
  });
}

/** The guest's sample town (s3 check "sample 10 x 3"): 10 projects, 3 plans each, made up, never the owner's work. */
export function sampleTown(): Tower[] {
  const names = ["Payments", "Login", "Search", "Shop app", "Reports", "Mail", "Billing", "Maps", "Chat", "Admin"];
  return names.map((n, i) => ({ id: "sample-" + i, name: n, colour: colourOf(i), plans: [],
    floors: [0, 1, 2].map((k) => ({ id: `sample-${i}-${k}`, working: (i + k) % 3 === 0 ? 1 : 0, waits: (i + k) % 4 === 0 ? 1 : 0 })) }));
}
