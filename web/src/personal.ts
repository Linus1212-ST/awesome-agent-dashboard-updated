// Personal Home's list and a task thread's context strip (plan 320158045dcd43998eaf s5). The owner's question, 2026-12-14
// (dec:735): "so how the session control of personal work? and how a person can relate what his/her context link with
// what session? how to continue the work?"; picks: work "Started from Personal" is personal (dec:736), "I like option a"
// = Home card + thread (dec:737), Home is "one list, needs-you first" (dec:738), "No tiles, task list only" (dec:739).
//
// A task is one session the bridge marked personal (bridge personal.py: personal/<session id>), or a personal start that
// has no session yet. Its state:
// - running: one of its runs is new, waiting, running or stopping;
// - done: the owner pressed Done on its thread;
// - needs you: otherwise. Its turn ended, so the next move is the owner's: the last reply (often a question) shows.
import type { Run, Session } from "./data";

export type PersonalMark = {
  id: string; sessionId: string; personal: boolean; done?: boolean; doneAt?: string | null;
  runs?: string[]; planIds?: string[]; at?: string; updatedAt?: string;
};
export type TaskState = "needs" | "running" | "done";
export type HomeTask = {
  key: string; // the session id, or the start's run id while its session is not made yet
  sessionId: string;
  title: string;
  state: TaskState;
  at: string; // since when it is in this state
  reply: string; // the last reply: the question when it needs you
  machine: string;
  cwd: string;
  live?: Run; // the run going now
  last?: Run; // the newest run
  runs: Run[];
  session?: Session;
};

export const RUN_GOING = new Set(["new", "waiting", "running", "stopping"]);
const ORDER: Record<TaskState, number> = { needs: 0, running: 1, done: 2 };
const firstLine = (t = "") => t.trim().split("\n").find((l) => l.trim())?.trim() ?? "";

export function homeTasks(marks: PersonalMark[], sessions: Session[], runs: Run[]): HomeTask[] {
  const bySid = new Map<string, Run[]>();
  const loose: Run[] = [];
  for (const r of runs) {
    if (r.personal !== true) continue;
    if (r.sessionId) bySid.set(r.sessionId, [...(bySid.get(r.sessionId) ?? []), r]);
    else if (r.action === "start" || r.action === "local") loose.push(r); // Q11: a local-model run from Personal is a task too
  }
  const shown = new Map(marks.filter((m) => m.personal).map((m) => [m.sessionId || m.id, m]));
  // a personal run whose session has no record yet (the bridge writes it as the run starts) is still a task
  for (const sid of bySid.keys()) if (!shown.has(sid) && !marks.some((m) => (m.sessionId || m.id) === sid)) shown.set(sid, { id: sid, sessionId: sid, personal: true });
  const tasks: HomeTask[] = [...shown.entries()].map(([sid, m]) => {
    const rs = [...(bySid.get(sid) ?? [])].sort((a, b) => (b.createdAt ?? "").localeCompare(a.createdAt ?? ""));
    const s = sessions.find((x) => x.id === sid);
    const live = rs.find((r) => RUN_GOING.has(r.status));
    const last = rs[0];
    const first = [...rs].reverse().find((r) => r.prompt)?.prompt;
    const state: TaskState = live ? "running" : m.done ? "done" : "needs";
    const at = state === "running" ? live?.startedAt ?? live?.createdAt ?? "" : state === "done" ? m.doneAt ?? m.updatedAt ?? "" :
      [last?.endedAt, s?.lastAt].filter(Boolean).sort().at(-1) ?? m.at ?? "";
    return {
      key: sid, sessionId: sid, state, at, live, last, runs: rs, session: s,
      title: s?.title || firstLine(s?.firstPrompt) || firstLine(first) || sid.slice(0, 8),
      reply: last?.status === "failed" ? `Failed: ${last.error ?? "no reason given"}` : s?.lastReply ?? "",
      machine: s?.machine ?? last?.machine ?? "", cwd: s?.cwd ?? last?.cwd ?? last?.folder ?? "",
    };
  });
  for (const r of loose) {
    // a local-model run has no session to continue: once it ends it is done, its answer is the result
    const ended: TaskState = r.action === "local" ? "done" : "needs";
    tasks.push({ key: r.id, sessionId: "", state: RUN_GOING.has(r.status) ? "running" : ended, at: (RUN_GOING.has(r.status) ? null : r.endedAt) ?? r.startedAt ?? r.createdAt,
      reply: r.status === "failed" ? `Failed: ${r.error ?? "no reason given"}` : "", title: firstLine(r.prompt) || "New task",
      machine: r.machine, cwd: r.folder ?? "", live: RUN_GOING.has(r.status) ? r : undefined, last: r, runs: [r] });
  }
  return homeOrder(tasks);
}

// One list, needs-you first (dec:738): needs you, the longest waiting first; running, the newest started first; done,
// the newest done first.
export function homeOrder(tasks: HomeTask[]): HomeTask[] {
  return [...tasks].sort((a, b) => ORDER[a.state] - ORDER[b.state] ||
    (a.state === "needs" ? a.at.localeCompare(b.at) : b.at.localeCompare(a.at)));
}

const isToday = (iso: string, now: Date) => !!iso && new Date(iso).toDateString() === now.toDateString();

// "2 need you · 3 running · 1 done today" (the mockup's count line); a part with 0 is left out, all 0 says so.
export function countLine(tasks: HomeTask[], now = new Date()): string {
  const needs = tasks.filter((t) => t.state === "needs").length;
  const running = tasks.filter((t) => t.state === "running").length;
  const done = tasks.filter((t) => t.state === "done" && isToday(t.at, now)).length;
  const parts = [needs && `${needs} need${needs === 1 ? "s" : ""} you`, running && `${running} running`, done && `${done} done today`].filter(Boolean);
  return parts.length ? parts.join(" · ") : "nothing open";
}

// The running task's one line: its headline (inbox tool headline) when set, else the last line of its live text.
export const liveLine = (r: Run | undefined, text = ""): string =>
  r?.headline?.now || text.trim().split("\n").filter((l) => l.trim()).at(-1)?.trim() || (r?.status === "waiting" ? "waiting for its turn" : "starting");

// The thread's answer from the bridge (texts.py thread): the whole talk and the files.
export type ThreadTurn = { n: number; at: string; prompt: string; text: string };
export type Thread = { sessionId: string; cwd: string; first: string; turns: ThreadTurn[]; read: string[]; wrote: string[] };
export type StripItem = { k: "folder" | "read" | "wrote" | "first ask" | "session" | "started"; v: string; full?: string[] };

const base = (p: string) => p.split(/[\\/]/).filter(Boolean).at(-1) ?? p;
const names = (ps: string[], most = 3) => ps.length <= most ? ps.map(base).join(", ") : `${ps.slice(0, most).map(base).join(", ")} +${ps.length - most}`;

// The context strip (the owner's question "how a person can relate what his/her context link with what session"):
// folder, the files read and written, the first ask, the session id. A part with nothing is left out.
export function contextStrip(t: Pick<Thread, "cwd" | "read" | "wrote" | "first" | "sessionId">, startedAt = ""): StripItem[] {
  const out: StripItem[] = [];
  if (t.cwd) out.push({ k: "folder", v: t.cwd });
  if (t.read.length) out.push({ k: "read", v: names(t.read), full: t.read });
  if (t.wrote.length) out.push({ k: "wrote", v: names(t.wrote), full: t.wrote });
  if (t.first) out.push({ k: "first ask", v: t.first.length > 120 ? t.first.slice(0, 119) + "…" : t.first });
  if (t.sessionId) out.push({ k: "session", v: t.sessionId });
  if (startedAt) out.push({ k: "started", v: startedAt });
  return out;
}
