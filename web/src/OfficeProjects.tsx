// G11 (builder 1): the projects in the Office's own pane (the owner, 2026-12-30: G11 "A. Build in the Office", "B.
// Office-made controls per gap"). The list with a search; one project with its numbers, New, Rename, Set default, Delete
// (asks first), its apps (add, remove), its plans (open, move) and its sessions (open, move), 10 a page. Every press
// sends the order the Projects tab sends (projectData.ts sendProjects, SessionProject.tsx useMoveSession): an owner
// command the bridge runs itself (projects.py); refused is said in words.
import { useEffect, useMemo, useState } from "react";
import { OfficePane, useOfficeNav } from "./OfficePane";
import { useProjectsData } from "./Projects";
import { MoveSession, useMoveSession } from "./SessionProject";
import { HALL, appState } from "./ProjectApps";
import { deleteWhy, defaultOf, groupProjects, inUse, nameWhy, sendProjects, sessionState, usd2, useProjectStats, type ProjectGroup, type ProjectOp, type ProjectStat, type SessionLink } from "./projectData";
import { useCommand, usePager, useProjectSettings, type Plan, type Project, type UiApp } from "./data";
import { projectCounts, where } from "./fs";
import { useActive } from "./pageReads";
import { useBridges } from "./runTarget";
import { phaseName } from "./phases";
import { ago, nf } from "./fmt";
import { Part, TwoPress, errWords } from "./OfficeB1Bits";

type Press = (op: ProjectOp, on: { project?: string; name?: string; plan?: Plan; value?: { kind: string; target: string } }, words: string) => void;

/** the press of the Projects tab (Projects.tsx ProjectsView press): one owner command to the plan's box, else a box that is on */
function usePress() {
  const bridges = useBridges();
  const [sent, setSent] = useState<{ id: string; what: string } | null>(null);
  const [error, setError] = useState("");
  const cmd = useCommand(sent?.id ?? "");
  const host = (bridges.find((b) => b.online) ?? bridges[0])?.name ?? "";
  const press: Press = (op, on, words) => {
    const machine = on.plan?.machine || host;
    if (!machine) return setError("No bridge is on: the change cannot be sent now.");
    setError("");
    sendProjects(machine, op, { project: on.project, name: on.name, planId: on.plan?.id, value: on.value }, words)
      .then((id) => setSent({ id, what: words }), (e) => setError(errWords(e)));
  };
  const state = error ? error : !sent ? "" : cmd?.status === "failed" ? `${sent.what}: refused. ${cmd.error ?? ""}` : cmd?.status === "done" ? `${sent.what}: done` : `${sent.what}: sent`;
  return { press, state, bad: !!error || cmd?.status === "failed" };
}

export function ProjectsPane({ id, onClose, onBack }: { id?: string; onClose: () => void; onBack?: () => void }) {
  const data = useProjectsData(true);
  const settings = useProjectSettings();
  const stats = useProjectStats(true);
  const g = useMemo(() => {
    if (!data.projects || !data.plans) return null;
    const projects = [...data.projects].sort((a, b) => a.name.localeCompare(b.name));
    const fallback = defaultOf(settings, projects);
    return { projects, groups: groupProjects(projects, data.plans, [], fallback)
      .sort((a, b) => Number(!!a.project.archivedAt) - Number(!!b.project.archivedAt) || Number(b.isDefault) - Number(a.isDefault) || Number(!!b.project.builtIn) - Number(!!a.project.builtIn)) };
  }, [data.projects, data.plans, settings]);
  const one = id && g ? g.groups.find((x) => x.project.id === id) : undefined;
  const { press, state, bad } = usePress();
  const mover = useMoveSession(g?.projects);
  return (
    <OfficePane kind="projects" label="Projects" title={one ? one.project.name : "Projects"} onClose={onClose} onBack={onBack}>
      {!g ? <p className="ob1-muted" aria-busy="true">Loading projects</p>
        : id && !one ? <p className="ob1-muted">No project {id} here.</p>
        : one ? <OneProject g={one} projects={g.projects} press={press} stat={stats?.projects[one.project.id]} mover={mover} />
        : <AllProjects groups={g.groups} projects={g.projects} press={press} stats={stats?.projects} />}
      {(state || mover.error) && <p className={bad || mover.error ? "ob1-bad" : "ob1-ok"} role="status" data-press-state>{mover.error || state}</p>}
    </OfficePane>
  );
}

// ---- the list -----------------------------------------------------------------------------------------------------

function AllProjects({ groups, projects, press, stats }: { groups: ProjectGroup[]; projects: Project[]; press: Press; stats?: Record<string, ProjectStat> }) {
  const nav = useOfficeNav();
  const [q, setQ] = useState("");
  const [name, setName] = useState("");
  const [why, setWhy] = useState("");
  const [n, setN] = useState(10);
  const w = q.trim().toLowerCase();
  const shown = groups.map((g) => ({ g, hits: w && !g.project.name.toLowerCase().includes(w) ? g.plans.filter((r) => r.plan.title.toLowerCase().includes(w) || r.plan.id.startsWith(w)) : [] }))
    .filter((x) => !w || x.g.project.name.toLowerCase().includes(w) || x.hits.length);
  const make = () => {
    const bad = nameWhy(name, projects);
    if (bad) return setWhy(bad);
    setWhy("");
    press("create", { name: name.trim() }, `New project ${name.trim()}`);
    setName("");
  };
  const plans = groups.reduce((a, g) => a + g.plans.length, 0);
  return (
    <>
      <div className="oo-tiles">
        <div className="oo-tile"><b>{projects.length}</b><span>projects</span></div>
        <div className="oo-tile"><b>{plans}</b><span>plans</span></div>
      </div>
      <Part title="New project" band="go" data="new">
        <div className="ob1-acts">
          <input type="text" className="ob1-grow" value={name} aria-label="New project name" placeholder="New project name"
            onChange={(e) => { setName(e.target.value); setWhy(""); }} onKeyDown={(e) => { if (e.key === "Enter") make(); }} />
          <button className="oo-b oo-go" data-act="create" onClick={make}>+ New</button>
        </div>
        {why && <p className="ob1-bad" role="alert">{why}</p>}
      </Part>
      <Part title="Projects" band="info" extra={w ? `${shown.length} of ${groups.length}` : groups.length} data="list">
        <input type="search" className="ob1-find" value={q} aria-label="Search projects and plans" placeholder="Search projects and plans" onChange={(e) => { setQ(e.target.value); setN(10); }} />
        <ul className="ob1-rows">
          {shown.slice(0, n).map(({ g, hits }) => {
            const s = stats?.[g.project.id];
            return (
              <li key={g.project.id} data-project={g.project.id}>
                <button className="ob1-row" onClick={() => nav?.open({ kind: "projects", id: g.project.id })}>
                  <b>{g.project.name}</b>
                  {g.isDefault && <em className="ob1-tag">default</em>}{g.project.builtIn && <em className="ob1-tag">built in</em>}{g.project.archivedAt && <em className="ob1-tag">archived</em>}
                  <span className="ob1-muted"> {g.plans.length} plan{g.plans.length === 1 ? "" : "s"}{s ? ` · ${nf(s.all ?? s.sessions)} sessions` : ""}{s?.running ? ` · ${s.running} running` : ""}</span>
                </button>
                {hits.length > 0 && <ul className="ob1-rows ob1-sub-rows">{hits.slice(0, 5).map((r) => (
                  <li key={r.plan.id}><button className="ob1-row" onClick={() => nav?.openPlan(r.plan.id)}><span className="ob1-ph">{phaseName(r.phase)}</span> {r.plan.title}</button></li>
                ))}</ul>}
              </li>
            );
          })}
        </ul>
        {shown.length > n && <button className="oo-b oo-st" onClick={() => setN(n + 10)}>Show 10 more ({shown.length - n} left)</button>}
        {shown.length === 0 && <p className="ob1-muted">No project or plan holds “{q}”.</p>}
      </Part>
    </>
  );
}

// ---- one project --------------------------------------------------------------------------------------------------

function useCounts(project: string) {
  const [by, setBy] = useState<Record<string, number> | null | undefined>(undefined);
  const active = useActive();
  useEffect(() => {
    if (!active) return;
    let gone = false;
    projectCounts(project).then((r) => { if (!gone) setBy(r); }, () => { if (!gone) setBy(null); });
    return () => { gone = true; };
  }, [project, active]);
  return by;
}

function OneProject({ g, projects, press, stat, mover }: { g: ProjectGroup; projects: Project[]; press: Press; stat?: ProjectStat; mover: ReturnType<typeof useMoveSession> }) {
  const nav = useOfficeNav();
  const p = g.project;
  const builtIn = !!p.builtIn, archived = !!p.archivedAt;
  const by = useCounts(p.id);
  const [renaming, setRenaming] = useState(false);
  const [name, setName] = useState(p.name);
  const renameWhy = renaming ? nameWhy(name, projects, p.id) : "";
  const why = builtIn ? "built in: never deleted" : deleteWhy(g);
  const rename = () => {
    if (renameWhy) return;
    if (name.trim() !== p.name) press("rename", { project: p.id, name: name.trim() }, `Rename project ${p.name} to ${name.trim()}`);
    setRenaming(false);
  };
  return (
    <>
      <div className="oo-tiles" data-project-tiles={p.id}>
        <div className="oo-tile"><b>{g.plans.length}</b><span>plans</span></div>
        <div className="oo-tile"><b>{stat ? nf(stat.all ?? stat.sessions) : "none"}</b><span>sessions</span></div>
        <div className="oo-tile"><b>{stat ? stat.running : "none"}</b><span>running</span></div>
        <div className="oo-tile"><b>{stat ? usd2(stat.costUsd) : "none"}</b><span>cost 30 days</span></div>
        <div className="oo-tile"><b>{by ? nf(by.records ?? 0) : by === null ? "none" : "reading"}</b><span>KB records</span></div>
      </div>
      <Part title="Project" band="go" extra={g.isDefault ? "default" : builtIn ? "built in" : archived ? "archived" : undefined} data="project">
        <div className="ob1-acts">
          {!archived && nav?.toHouse && <button className="oo-b oo-go" data-act="house" onClick={() => nav.toHouse!(p.id)}>Go to the house</button>}
          {archived && <button className="oo-b oo-go" data-act="unarchive" onClick={() => press("unarchive", { project: p.id }, `Unarchive project ${p.name}`)}>Unarchive</button>}
          {!g.isDefault && !builtIn && !archived && <button className="oo-b oo-st" data-act="set_default" onClick={() => press("set_default", { project: p.id }, `Set default project ${p.name}`)}>Set default</button>}
          {!builtIn && !renaming && <button className="oo-b oo-st" data-act="rename" onClick={() => { setName(p.name); setRenaming(true); }}>Rename</button>}
          {!g.isDefault && !builtIn && !archived && <button className="oo-b oo-st" data-act="archive" title="Take it out of the Office and out of every project list. Nothing is deleted; Unarchive brings it back."
            onClick={() => press("archive", { project: p.id }, `Archive project ${p.name}`)}>Archive</button>}
          {why ? <span className="ob1-muted" data-delete-why>Delete: {why}</span>
            : <TwoPress label="Delete" again="Press again to delete" cls="oo-stop" data="delete" title="Empty project: deleted by the bridge"
              act={() => press("delete", { project: p.id }, `Delete project ${p.name}`)} />}
        </div>
        {renaming && (
          <div className="ob1-acts">
            <input type="text" className="ob1-grow" value={name} autoFocus aria-label={`New name for ${p.name}`} onChange={(e) => setName(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") rename(); if (e.key === "Escape") setRenaming(false); }} />
            <button className="oo-b oo-go" data-act="rename-save" disabled={!!renameWhy} onClick={rename}>Save name</button>
            <button className="oo-b oo-st" onClick={() => setRenaming(false)}>Cancel</button>
            {renameWhy && <span className="ob1-bad" role="alert">{renameWhy}</span>}
          </div>
        )}
      </Part>
      {p.id === HALL ? <HallApps projects={inUse(projects)} /> : !builtIn && <Apps project={p} press={press} />}
      <Plans g={g} projects={projects} press={press} />
      <Sessions project={p.id} total={stat?.all} projects={projects} mover={mover} />
    </>
  );
}

const KIND = { url: "URL", file: "File", build: "Build" } as const;
function AppLine({ a, owner }: { a: UiApp; owner?: string }) {
  const [label] = appState(a);
  return <><span className="ob1-ph">{label}</span> <b>{owner ? owner + " / " : ""}{a.name}</b> <span className="ob1-muted ob1-wrap">{KIND[a.kind]} {a.target}{a.checkedAt ? ` · checked ${a.checkedAt.slice(0, 10)}` : ""}</span></>;
}

/** a project's apps with a UI (ProjectApps.tsx): add, remove (asks first) */
function Apps({ project, press }: { project: Project; press: Press }) {
  const apps = project.apps ?? [];
  const [name, setName] = useState(""), [kind, setKind] = useState<UiApp["kind"]>("url"), [target, setTarget] = useState(""), [why, setWhy] = useState("");
  const add = () => {
    const n = name.trim(), t = target.trim();
    if (!n) return setWhy("Write the app's name.");
    if (!t) return setWhy("Write where it opens.");
    if (kind === "url" && !/^https?:\/\//.test(t)) return setWhy("A URL starts with http:// or https://.");
    if (apps.some((a) => a.name.toLowerCase() === n.toLowerCase())) return setWhy(`This project has an app named ${n} already.`);
    setWhy("");
    press("add_app", { project: project.id, name: n, value: { kind, target: t } }, `Add app ${n} to project ${project.name}`);
    setName(""); setTarget("");
  };
  return (
    <Part title="Apps with UI" band="info" extra={apps.length} data="apps">
      {apps.length === 0 && <p className="ob1-muted">No app marked: no avatar in the UI/UX Hall.</p>}
      <ul className="ob1-rows">
        {apps.map((a) => (
          <li key={a.name} className="ob1-line" data-ux-app={a.name}>
            <span className="ob1-grow"><AppLine a={a} /></span>
            <TwoPress label="Remove" again="Press again to remove" cls="oo-stop" data="remove_app"
              act={() => press("remove_app", { project: project.id, name: a.name }, `Remove app ${a.name} from project ${project.name}`)} />
          </li>
        ))}
      </ul>
      <div className="ob1-acts">
        <input type="text" value={name} onChange={(e) => { setName(e.target.value); setWhy(""); }} placeholder="App name" aria-label="App name" />
        <select value={kind} onChange={(e) => setKind(e.target.value as UiApp["kind"])} aria-label="How to open it">
          <option value="url">URL</option><option value="file">File</option><option value="build">Build</option>
        </select>
        <input type="text" className="ob1-grow" value={target} onChange={(e) => { setTarget(e.target.value); setWhy(""); }} onKeyDown={(e) => { if (e.key === "Enter") add(); }}
          placeholder={kind === "url" ? "https://" : kind === "file" ? "Full path of the page file" : "Folder and build command"} aria-label="Where it opens" />
        <button className="oo-b oo-go" data-act="add_app" onClick={add}>+ Add app</button>
      </div>
      {why && <p className="ob1-bad" role="alert">{why}</p>}
    </Part>
  );
}
function HallApps({ projects }: { projects: Project[] }) {
  const rows = projects.flatMap((p) => (p.apps ?? []).map((a) => ({ a, p })));
  return (
    <Part title="Apps in the hall" band="info" extra={rows.length} data="apps">
      <ul className="ob1-rows">{rows.map((r) => <li key={r.p.id + r.a.name} className="ob1-line"><span className="ob1-grow"><AppLine a={r.a} owner={r.p.name} /></span></li>)}</ul>
    </Part>
  );
}

/** the plans of a project, newest first, 10 a page: open one, or move it to another project (its KB records follow it) */
function Plans({ g, projects, press }: { g: ProjectGroup; projects: Project[]; press: Press }) {
  const nav = useOfficeNav();
  const [n, setN] = useState(10);
  const [moving, setMoving] = useState("");
  const others = inUse(projects).filter((p) => p.id !== g.project.id);
  const [to, setTo] = useState("");
  const target = others.some((p) => p.id === to) ? to : others[0]?.id ?? "";
  return (
    <Part title="Plans" band="info" extra={g.plans.length} data="plans">
      {g.plans.length === 0 && <p className="ob1-muted">No plans here.</p>}
      <ul className="ob1-rows">
        {g.plans.slice(0, n).map((r) => (
          <li key={r.plan.id} className="ob1-line" data-plan={r.plan.id}>
            <button className="ob1-row ob1-grow" title={r.plan.title} onClick={() => nav?.openPlan(r.plan.id)}><span className="ob1-ph">{phaseName(r.phase)}</span> {r.plan.title}</button>
            {moving === r.plan.id ? (
              <span className="ob1-acts">
                <select value={target} onChange={(e) => setTo(e.target.value)} aria-label={`Move ${r.plan.title} to`}>
                  {others.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
                <button className="oo-b oo-go" data-act="move_plan" onClick={() => {
                  press("move_plan", { project: target, plan: r.plan }, `Move plan ${r.plan.id.slice(0, 8)} to project ${others.find((p) => p.id === target)?.name ?? target}`);
                  setMoving("");
                }}>Move here</button>
                <button className="oo-b oo-st" onClick={() => setMoving("")}>Cancel</button>
              </span>
            ) : <button className="oo-b oo-st" data-act="move-open" disabled={!others.length} title="Move this plan to another project; its KB records follow it" onClick={() => setMoving(r.plan.id)}>Move</button>}
          </li>
        ))}
      </ul>
      {g.plans.length > n && <button className="oo-b oo-st" onClick={() => setN(n + 10)}>Show 10 more ({g.plans.length - n} left)</button>}
    </Part>
  );
}

/** every session of the project (SessionProject.tsx ProjectSessions), 10 a page, at work first: open, or move */
function Sessions({ project, total, projects, mover }: { project: string; total?: number; projects: Project[]; mover: ReturnType<typeof useMoveSession> }) {
  const nav = useOfficeNav();
  const pager = usePager<SessionLink>("sessionLinks", "sort", null, true, where("project", "==", project));
  const [asked, setAsked] = useState(false);
  useEffect(() => { if (!asked) { setAsked(true); pager.more(); } }); // eslint-disable-line react-hooks/exhaustive-deps
  const rows = pager.rows.filter((s) => !(s.id in mover.moved) || mover.moved[s.id] === project);
  return (
    <Part title="Sessions" band="info" extra={total != null ? `${rows.length} of ${nf(total)}` : rows.length} data="sessions">
      {!pager.pages ? <p className="ob1-muted" aria-busy="true">Sessions loading</p> : !rows.length && pager.done ? <p className="ob1-muted">No session here yet.</p> : (
        <ul className="ob1-rows">
          {rows.map((s) => (
            <li key={s.id} className="ob1-line" data-session={s.id}>
              <button className="ob1-row ob1-grow" title={`${s.title || "(no title yet)"} · ${s.id.slice(0, 8)}`} onClick={() => nav?.openSession(s.id)}>
                <span className="ob1-ph">{sessionState(s) || (s.lastAt ? ago(s.lastAt + "Z") : "ran")}</span> {s.title || "(no title yet)"}
                <span className="ob1-muted"> · {s.runs} run{s.runs === 1 ? "" : "s"}{s.runs ? ` · ${usd2(s.costUsd)}` : ""}</span>
              </button>
              {s.movable && <MoveSession projects={projects} current={project} toNone={s.byHand} label="Move" onMove={(to) => mover.move(s.id, to, s.title)} />}
            </li>
          ))}
        </ul>
      )}
      {pager.pages > 0 && !pager.done && <button className="oo-b oo-st" disabled={pager.loading} onClick={pager.more}>{pager.loading ? "Loading" : "Show 10 more"}</button>}
    </Part>
  );
}
