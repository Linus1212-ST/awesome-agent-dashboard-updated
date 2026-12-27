// The Office's galaxy theme (the owner, 2026-12-17: "look good, now create this theme into my office to use as galaxy
// theme, and I want the free movement camera"). It takes the town's place on the first level; a planet's card opens its
// floor, a project system's card walks into its building (the same Office levels). Scene: office3d/galaxy.ts.
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { ListFilter, typedInto, useListFilter } from "./ListFilter";
import { passes } from "./filter";
import { galaxyFields } from "./filterFields";
import { readRunsSince, useAllSteps, type InboxItem, type Plan, type Run } from "./data";
import { isOpen, type Tower } from "./office3d/model";
import type { GData, GPlan, Galaxy } from "./office3d/galaxy";
import type { FreeSess } from "./office3d/freeWalk";
import { isStaleChunk, reloadForNewDeploy } from "./reload";
import "./office-galaxy.css";

const DAYS = 7; // moons and sparks count the last 7 days: one read of about 1 MB every 5 minutes, not the 4 MB of all time
const LIVE = new Set(["new", "waiting", "running", "paused", "stopping"]);
const mins = (iso?: string | null) => { const t = iso ? Date.parse(iso) : NaN; return Number.isFinite(t) ? Math.max(0, Math.floor((Date.now() - t) / 60000)) : 1e6; };
const agoText = (m: number) => (m < 60 ? `${m} min ago` : m < 2880 ? `${Math.floor(m / 60)} h ago` : `${Math.floor(m / 1440)} days ago`);
const firstLine = (r: Run) => (r.headline?.now || r.ownerText || r.prompt || r.action || "").split("\n")[0].slice(0, 70);

/** Build the galaxy's data from the Office's own: towers (projects and their plans), the runs, what waits for you. */
export function galaxyData(towers: Tower[], runs: Run[], live: Run[], inbox: InboxItem[], doneSteps: Map<string, number>, free: FreeSess[] = []): GData {
  const byPlan = new Map<string, Run[]>(); for (const r of runs) if (r.planId) (byPlan.get(r.planId) ?? byPlan.set(r.planId, []).get(r.planId)!).push(r);
  const liveSid = new Set(live.filter((r) => LIVE.has(r.status)).map((r) => r.sessionId).filter(Boolean) as string[]);
  const open = inbox.filter(isOpen);
  const plans: GPlan[] = [];
  for (const t of towers) {
    const byAge = [...t.plans].sort((a, b) => (a.createdAt ?? "").localeCompare(b.createdAt ?? ""));
    for (const p of t.plans) {
      const R = (byPlan.get(p.id) ?? []).sort((a, b) => (a.createdAt ?? "").localeCompare(b.createdAt ?? ""));
      const ag = new Map<string, { runs: number; last: Run }>();
      for (const r of R) { if (!r.sessionId) continue; const a = ag.get(r.sessionId); if (a) { a.runs++; a.last = r; } else ag.set(r.sessionId, { runs: 1, last: r }); }
      const agents = [...ag.entries()].map(([sid, a]) => ({ t: firstLine(a.last) || sid.slice(0, 8), runs: a.runs, live: liveSid.has(sid), m: mins(a.last.startedAt ?? a.last.createdAt) })).sort((a, b) => a.m - b.m);
      if (p.sessionId && !ag.has(p.sessionId) && liveSid.has(p.sessionId)) agents.unshift({ t: "the plan's own session", runs: 0, live: true, m: 0 });
      const sids = new Set([...ag.keys(), p.sessionId]);
      const held = open.filter((x) => x.planId === p.id || (!x.planId && x.sessionId && sids.has(x.sessionId))).map((x) => ({ t: x.title, ago: agoText(mins(x.createdAt)) }));
      const state = p.status === "done" ? "done" : p.status === "closed" && (p.phase ?? "explore") !== "done" ? "closed" : p.phase ?? "explore";
      plans.push({ id: p.id, t: p.title, proj: t.name, projId: t.id, state, open: p.status === "open", v: String(p.current ?? 1), m: mins(p.updatedAt ?? p.createdAt), n: byAge.indexOf(p) + 1,
        agents: agents.slice(0, 40), nAgents: agents.length, runs: R.length, r1h: R.filter((r) => mins(r.createdAt) < 60).length, r24: R.filter((r) => mins(r.createdAt) < 1440).length,
        sdone: doneSteps.get(p.id) ?? 0, held });
    }
  }
  return { plans, projects: towers.map((t) => ({ id: t.id, name: t.name })), window: `last ${DAYS} days`, free: free.map((f) => ({ id: f.id, t: f.t, live: f.live, m: mins(f.lastAt) })) };
}

export function GalaxyView({ towers, live, inbox, onFloor, onBuilding, menu, free = [], onOpenSession }: { towers: Tower[]; plans: Plan[]; live: Run[]; inbox: InboxItem[];
  onFloor: (project: string, plan: string) => void; onBuilding: (project: string) => void; menu: ReactNode; free?: FreeSess[]; onOpenSession?: (id: string) => void }) {
  const box = useRef<HTMLDivElement>(null), scene = useRef<Galaxy | null>(null);
  const [runs, setRuns] = useState<Run[] | null>(null);
  const [err, setErr] = useState("");
  const [filterBox, setFilterBox] = useState<HTMLElement | null>(null); // the tag list's place for the filter
  const lf = useListFilter("galaxy");
  const fields = useMemo(galaxyFields, []);
  const steps = useAllSteps();
  useEffect(() => {
    let stop = false;
    const read = () => readRunsSince(new Date(Date.now() - DAYS * 86400000).toISOString()).then((r) => { if (!stop) setRuns(r); }, (e) => { if (!stop) setErr(String(e)); });
    read(); const i = setInterval(read, 5 * 60000); return () => { stop = true; clearInterval(i); };
  }, []);
  const doneSteps = useMemo(() => { const m = new Map<string, number>(); for (const s of steps ?? []) if (s.state === "done") m.set(s.planId, (m.get(s.planId) ?? 0) + 1); return m; }, [steps]);
  const freeKey = free.map((f) => f.id + (f.live ? 1 : 0)).join(",");
  const data = useMemo(() => (runs ? galaxyData(towers, runs, live, inbox, doneSteps, free) : null), [towers, runs, live, inbox, doneSteps, freeKey]);
  const hooks = useRef({ onFloor, onBuilding, onOpenSession }); hooks.current = { onFloor, onBuilding, onOpenSession };
  const ready = !!data;
  useEffect(() => {
    if (!ready || !box.current) return;
    let gone = false;
    (async () => {
      try {
        const { runGalaxy } = await import("./office3d/galaxy");
        if (gone || !box.current) return;
        scene.current = runGalaxy(box.current, data!, { openFloor: (pr, pl) => hooks.current.onFloor(pr, pl), openBuilding: (pr) => hooks.current.onBuilding(pr), openSession: (id) => hooks.current.onOpenSession?.(id) });
        (window as unknown as { __galaxy?: Galaxy }).__galaxy = scene.current;
        setFilterBox(scene.current.filterBox());
      } catch (e) { if (isStaleChunk(e) && reloadForNewDeploy()) return; setErr(String(e)); }
    })();
    return () => { gone = true; scene.current?.stop(); scene.current = null; setFilterBox(null); };
  }, [ready]);
  useEffect(() => { if (data) scene.current?.set(data); }, [data]);
  // the filter's picks decide which plans keep a row and a tag; a field word typed in the tag search becomes a pick
  useEffect(() => { if (filterBox) scene.current?.setFilter((p) => passes(p, fields, lf.picks), typedInto(lf, fields, data?.plans)); }, [filterBox, lf.picks, data]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="ow-fill gx-wrap">
      {/* the corner: ≡ and the place's title only (the owner's pick C, 2026-12-17) */}
      <div className="gx-menu">{menu}</div>
      <div className="gx" ref={box} data-theme="galaxy">{!data && !err && <p className="gx-wait">Reading the runs of the {`last ${DAYS} days`}</p>}</div>
      {filterBox && data && createPortal(<ListFilter f={lf} fields={fields} rows={data.plans} what="plans" />, filterBox)}
      {err && <p className="bad small">The galaxy could not start: {err}</p>}
    </div>
  );
}
