import type { Plan, Project } from "./data";
import { COST, type Field, NONE, WHEN, costOf, val, when, yesNo } from "./filter";
import type { SlimInbox, SlimRun, SlimSession } from "./filterRows";
import type { FreeSess } from "./office3d/freeWalk";
import type { GPlan } from "./office3d/galaxy";
import type { PlanRow } from "./projectData";
import type { Rec } from "./Records";
import type { TelRow } from "./telemetry";

// The fields of each list's filter (the owner approved the list on the preview, 2026-12-28: "Build these fields").
// key: the word typed in a search box (project:). A field is drawn for every list that has it, also when all rows hold
// one value today (Box), as approved.
export type Names = { project: (id: string) => string; plan: (id: string) => string };
export const NO_PROJECT = "no project", NO_PLAN = "no plan";
export function namesOf(projects: readonly Project[] | null | undefined, plans: readonly Pick<Plan, "id" | "title">[] | null | undefined): Names {
  const pj = new Map((projects ?? []).map((p) => [p.id, p.name])), pl = new Map((plans ?? []).map((p) => [p.id, p.title]));
  return { project: (id) => (id ? pj.get(id) ?? id : NO_PROJECT), plan: (id) => (id ? pl.get(id) ?? `plan ${id.slice(0, 8)}` : NO_PLAN) };
}
const dated = <R,>(key: string, label: string, at: (r: R) => string | undefined, main = false): Field<R> => ({ key, label, main, of: (r) => [when(at(r))], order: WHEN });
const cost = <R,>(of: (r: R) => number | undefined): Field<R> => ({ key: "cost", label: "Cost", of: (r) => [costOf(of(r))], order: COST });

export const sessionFields = (n: Names, pins: readonly string[]): Field<SlimSession>[] => [
  { key: "project", label: "Project", main: true, of: (r) => [r.project], name: n.project },
  { key: "state", label: "State", main: true, of: (r) => [r.running ? "running" : r.held ? "held" : "ended"], order: ["running", "held", "ended"] },
  dated("lastactive", "Last active", (r) => r.at, true),
  { key: "model", label: "Model", main: true, of: (r) => (r.models.length ? r.models : [NONE]) },
  { key: "worktype", label: "Work type", of: (r) => [val(r.workType)] },
  { key: "box", label: "Box", of: (r) => [val(r.machine)] },
  cost((r) => r.costUsd),
  { key: "subagents", label: "Subagents", of: (r) => [r.subagents > 0 ? "with subagents" : NONE] },
  { key: "movedbyhand", label: "Moved by hand", of: (r) => [yesNo(r.byHand)] },
  { key: "folder", label: "Folder", of: (r) => [val(r.cwd)] },
  { key: "pinned", label: "Pinned", of: (r) => [yesNo(pins.includes(r.id))] },
];
export const runFields = (n: Names): Field<SlimRun>[] => [
  { key: "project", label: "Project", main: true, of: (r) => [r.project], name: n.project },
  { key: "status", label: "Status", main: true, of: (r) => [val(r.status)], order: ["running", "waiting", "new", "failed", "stopped", "lost", "cancelled", "done"] },
  dated("started", "Started", (r) => r.at, true),
  { key: "model", label: "Model", main: true, of: (r) => [val(r.model)] },
  { key: "action", label: "Action", of: (r) => [val(r.action)] },
  { key: "plan", label: "Plan", of: (r) => [r.planId], name: n.plan },
  { key: "effort", label: "Effort", of: (r) => [val(r.effort)] },
  { key: "mode", label: "Mode", of: (r) => [val(r.mode)] },
  { key: "box", label: "Box", of: (r) => [val(r.machine)] },
  cost((r) => r.costUsd),
  { key: "kind", label: "Kind", of: (r) => [val(r.kind)] },
  { key: "personal", label: "Personal", of: (r) => [yesNo(r.personal)] },
];
export const inboxFields = (n: Names): Field<SlimInbox>[] => [
  { key: "kind", label: "Kind", main: true, of: (r) => [val(r.kind)] },
  { key: "status", label: "Status", main: true, of: (r) => [val(r.status)] },
  { key: "project", label: "Project", main: true, of: (r) => [r.project], name: n.project },
  dated("asked", "Asked", (r) => r.at, true),
  { key: "topic", label: "Topic", of: (r) => [val(r.topic)] },
  { key: "plan", label: "Plan", of: (r) => [r.planId], name: n.plan },
  { key: "box", label: "Box", of: (r) => [val(r.machine)] },
  { key: "worktype", label: "Work type", of: (r) => [val(r.workType)] },
];
export const planFields = (n: Names, projectOf: (p: Plan) => string): Field<Plan>[] => [
  { key: "project", label: "Project", main: true, of: (p) => [projectOf(p)], name: n.project },
  { key: "phase", label: "Phase", main: true, of: (p) => [val(p.phase)], order: ["explore", "build", "verify", "remove", "optimize", "done"] },
  { key: "status", label: "Status", main: true, of: (p) => [val(p.status)], order: ["open", "done", "closed"] },
  dated("updated", "Updated", (p) => p.updatedAt),
  { key: "kind", label: "Kind", of: (p) => [val(p.kind)] },
  { key: "box", label: "Box", of: (p) => [val(p.machine)] },
];
// the Projects page: the same fields over its plan rows (a row's phase is the page's own reading of the plan)
export const planRowFields = (n: Names, projectOf: (p: Plan) => string): Field<PlanRow>[] =>
  planFields(n, projectOf).map((f) => (f.key === "phase" ? { ...f, of: (r: PlanRow) => [val(r.phase)] } : { ...f, of: (r: PlanRow) => f.of(r.plan) }));
export const recordFields = (n: Names): Field<Rec>[] => [
  { key: "type", label: "Type", main: true, of: (r) => [val(r.type)], order: ["dec", "att", "les", "rule", "find"] },
  { key: "project", label: "Project", main: true, of: (r) => [r.project ?? ""], name: n.project },
  { key: "area", label: "Area", main: true, of: (r) => [val(r.area)] },
  { key: "status", label: "Status", main: true, of: (r) => [val(r.status)] },
  { key: "kind", label: "Kind", of: (r) => [val(r.kind)] },
  { key: "important", label: "Important", of: (r) => [yesNo(r.important)] },
  { key: "plan", label: "Plan", of: (r) => [r.plan ?? ""], name: n.plan },
  dated("added", "Added", (r) => r.createdAt),
];
export const reportFields = (): Field<TelRow>[] => [
  { key: "project", label: "Project", main: true, of: (r) => [val(r.project, NO_PROJECT)] },
  { key: "model", label: "Model", main: true, of: (r) => [val(r.model)] },
  { key: "state", label: "State", main: true, of: (r) => [val(r.status)], order: ["failed", "stopped", "lost", "done"] },
  { key: "day", label: "Day", of: (r) => [val(r.day)] },
  cost((r) => r.cost),
];
export const freeFields = (): Field<FreeSess>[] => [
  dated("lastactive", "Last active", (r) => r.lastAt, true),
  { key: "model", label: "Model", main: true, of: (r) => (r.models?.length ? r.models : [NONE]) },
  cost((r) => r.cost),
];
export const galaxyFields = (): Field<GPlan>[] => [
  { key: "project", label: "Project", main: true, of: (p) => [val(p.proj, NO_PROJECT)] },
  { key: "state", label: "State", main: true, of: (p) => [val(p.state)], order: ["explore", "build", "verify", "remove", "optimize", "done", "closed"] },
  { key: "agents", label: "Agents at work", main: true, of: (p) => [p.agents.some((a) => a.live) ? "at work" : NONE] },
  { key: "alerts", label: "Alerts", main: true, of: (p) => [p.held.length ? "needs you" : NONE] },
];
