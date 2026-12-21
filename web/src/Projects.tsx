// The Projects tab (plan 54825b10 s4; the owner, 2026-12-15: "thêm trang quản lý project"; on the preview, 2026-12-16:
// "Build as shown", "I also want a search and filter box so add it on top"): every project folds open to its plans and
// its KB count; make, rename, set the default, delete, move a plan (its KB records follow it). The bridge does every
// change (projects.py through an owner command); the page only reads. Lists are plain text lines, as Linux `ls`.
import { useEffect, useMemo, useState } from "react";
import { Section } from "./Section";
import { collection, onSnapshot, query } from "./fs";
import { db } from "./firebase";
import { useActive } from "./pageReads";
import { useCommand, useProjectSettings, type Plan, type Project } from "./data";
import { useKept } from "./kept";
import { PHASES, type Phase } from "./phases";
import { useBridges } from "./runTarget";
import { defaultOf, deleteWhy, filterGroups, groupProjects, nameWhy, sendProjects, shownPlans, type Filter, type ProjectGroup, type ProjectOp } from "./projectData";
import { nf } from "./fmt";

export type ProjectsData = { projects: Project[] | null; plans: Plan[] | null };
// read only while the Projects tab is open: every project and every plan (a project lists all its plans, not the newest ten)
export function useProjectsData(on: boolean): ProjectsData {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [plans, setPlans] = useState<Plan[] | null>(null);
  const active = useActive();
  useEffect(() => {
    if (!active || !on) return;
    const a = onSnapshot(query(collection(db, "projects")), (s) => setProjects(s.docs.map((d) => d.data() as Project)));
    const b = onSnapshot(query(collection(db, "plans")), (s) => setPlans(s.docs.map((d) => d.data() as Plan)));
    return () => { a(); b(); };
  }, [active, on]);
  return { projects, plans };
}

type Recs = readonly { project?: string; plan?: string }[] | null;
function useGroups(d: ProjectsData, recs: Recs) {
  const settings = useProjectSettings();
  return useMemo(() => {
    if (!d.projects || !d.plans) return null;
    const projects = [...d.projects].sort((a, b) => a.name.localeCompare(b.name));
    const fallback = defaultOf(settings, projects);
    return { projects, fallback, groups: groupProjects(projects, d.plans, recs ?? [], fallback).sort((a, b) => Number(b.isDefault) - Number(a.isDefault)) };
  }, [d.projects, d.plans, recs, settings]);
}

// The left panel: the projects as rows; a press shows that project alone (the same pick as the filter box)
export function ProjectsSide({ data, recs, picked, onPick }: { data: ProjectsData; recs: Recs; picked: string; onPick: (id: string) => void }) {
  const g = useGroups(data, recs);
  if (!g) return <ul className="list"><li className="muted row" aria-busy="true">Loading projects</li></ul>;
  return (
    <ul className="list">
      <li className={picked === "" ? "row on" : "row"} onClick={() => onPick("")}>
        <div className="grow"><div className="title">All projects</div><div className="muted small">{g.projects.length} projects · {shownPlans(g.groups)} plans</div></div>
      </li>
      {g.groups.map((x) => (
        <li key={x.project.id} className={picked === x.project.id ? "row on" : "row"} onClick={() => onPick(x.project.id)}>
          <div className="grow">
            <div className="title">{x.project.name}{x.isDefault && <span className="pj-def"> (default)</span>}</div>
            <div className="muted small">{x.plans.length} plans{recs ? ` · ${nf(x.records)} records` : ""}</div>
          </div>
        </li>
      ))}
    </ul>
  );
}

type Press = (op: ProjectOp, on: { project?: string; name?: string; plan?: Plan }, words: string) => void;

export function ProjectsView({ data, recs, picked, onPick }: { data: ProjectsData; recs: Recs; picked: string; onPick: (id: string) => void }) {
  const g = useGroups(data, recs);
  const bridges = useBridges();
  const [sent, setSent] = useState<{ id: string; what: string } | null>(null);
  const [error, setError] = useState("");
  const cmd = useCommand(sent?.id ?? "");
  const host = (bridges.find((b) => b.online) ?? bridges[0])?.name ?? "";
  const press: Press = (op, on, words) => {
    const machine = on.plan?.machine || host;
    if (!machine) return setError("No bridge is on: the change cannot be sent now.");
    setError("");
    sendProjects(machine, op, { project: on.project, name: on.name, planId: on.plan?.id }, words)
      .then((id) => setSent({ id, what: words }), (e) => setError(String((e as { code?: string }).code ?? e)));
  };
  if (!g) return <div><h1>Projects</h1><p className="muted" aria-busy="true">Loading projects</p></div>;
  const refused = cmd?.status === "failed" ? `${sent?.what}: refused. ${cmd.error ?? ""}` : "";
  return <ProjectsBody groups={g.groups} projects={g.projects} recsLoaded={!!recs} picked={picked} onPick={onPick} press={press} error={error || refused} />;
}

// The drawn page, from plain values (tests/projectCards.test.ts)
export function ProjectsBody({ groups, projects, recsLoaded, picked, onPick, press, error }: {
  groups: ProjectGroup[]; projects: Project[]; recsLoaded: boolean; picked: string; onPick: (id: string) => void; press: Press; error?: string;
}) {
  const [name, setName, nameSent] = useKept("projects.new");
  const [q, setQ] = useState("");
  const [phase, setPhase] = useState<Phase | "">("");
  const [nameError, setNameError] = useState("");
  const filter: Filter = { q, project: projects.some((p) => p.id === picked) ? picked : "", phase };
  const shown = filterGroups(groups, filter);
  const narrowed = q.trim() !== "" || phase !== "";
  const total = shownPlans(groups), left = shownPlans(shown);
  const make = () => {
    const why = nameWhy(name, projects);
    if (why) return setNameError(why);
    setNameError("");
    press("create", { name: name.trim() }, `New project ${name.trim()}`);
    nameSent();
    setName("");
  };
  return (
    <div className="pj" data-projects>
      <h1>Projects</h1>
      <p className="muted small">{projects.length} projects · {total} plans. A plan belongs to one project; a project has its own KB records.</p>
      <div className="pj-bar" role="search">
        <input type="search" className="pj-find" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search plans by title or id" aria-label="Search plans by title or id" />
        <select value={filter.project} onChange={(e) => onPick(e.target.value)} aria-label="Filter by project">
          <option value="">All projects</option>
          {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <select value={phase} onChange={(e) => setPhase(e.target.value as Phase | "")} aria-label="Filter by phase">
          <option value="">All phases</option>
          {PHASES.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <span className="stat" data-shown>{left} of {total} plans</span>
        {(narrowed || filter.project) && <button className="chip" onClick={() => { setQ(""); setPhase(""); onPick(""); }}>Clear</button>}
      </div>
      <div className="pj-bar">
        <input type="text" value={name} onChange={(e) => { setName(e.target.value); setNameError(""); }} placeholder="New project name" aria-label="New project name"
          onKeyDown={(e) => { if (e.key === "Enter") make(); }} />
        <button className="chip primary" onClick={make}>+ New project</button>
        {nameError && <span className="bad small" role="alert">{nameError}</span>}
      </div>
      {error && <p className="bad small" role="alert" data-refused>{error}</p>}
      {shown.length === 0 && <p className="muted">No plan matches. Clear the search to see every project.</p>}
      {shown.map((g) => (
        <Section key={g.project.id + (narrowed ? ":found" : "")} id={"projects." + g.project.id} open={g.isDefault} main={narrowed}
          title={<span className={g.isDefault ? "pj-def" : undefined}>{g.project.name}{g.isDefault ? " (default)" : ""}</span>}
          extra={`${g.plans.length} ${narrowed ? "found" : g.plans.length === 1 ? "plan" : "plans"} · ${recsLoaded ? `${nf(g.records)} records` : "records loading"}`}>
          <ProjectCard g={g} projects={projects} recsLoaded={recsLoaded} press={press} />
        </Section>
      ))}
    </div>
  );
}

function ProjectCard({ g, projects, recsLoaded, press }: { g: ProjectGroup; projects: Project[]; recsLoaded: boolean; press: Press }) {
  const [renaming, setRenaming] = useState(false);
  const [name, setName] = useState(g.project.name);
  const [moving, setMoving] = useState("");
  const others = projects.filter((p) => p.id !== g.project.id);
  const [to, setTo] = useState("");
  const target = others.some((p) => p.id === to) ? to : others[0]?.id ?? "";
  const why = deleteWhy(g);
  const renameWhy = renaming ? nameWhy(name, projects, g.project.id) : "";
  const rename = () => {
    if (renameWhy) return;
    if (name.trim() !== g.project.name) press("rename", { project: g.project.id, name: name.trim() }, `Rename project ${g.project.name} to ${name.trim()}`);
    setRenaming(false);
  };
  return (
    <div data-project={g.project.id}>
      <div className="pj-bar">
        {!g.isDefault && <button className="chip" onClick={() => press("set_default", { project: g.project.id }, `Set default project ${g.project.name}`)}>Set default</button>}
        {renaming ? (
          <>
            <input type="text" value={name} autoFocus aria-label={`New name for ${g.project.name}`} onChange={(e) => setName(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") rename(); if (e.key === "Escape") setRenaming(false); }} />
            <button className="chip primary" disabled={!!renameWhy} onClick={rename}>Save name</button>
            <button className="chip" onClick={() => setRenaming(false)}>Cancel</button>
            {renameWhy && <span className="bad small" role="alert">{renameWhy}</span>}
          </>
        ) : <button className="chip" onClick={() => { setName(g.project.name); setRenaming(true); }}>Rename</button>}
        <button className="chip pj-del" disabled={!!why} onClick={() => press("delete", { project: g.project.id }, `Delete project ${g.project.name}`)}>
          Delete{why ? ` (${why})` : " (empty: allowed)"}
        </button>
        {g.isDefault && <span className="muted small">a new plan with no project goes here</span>}
      </div>
      {g.plans.length === 0 && <p className="muted small">No plans here. Move on a plan moves it here, and its KB records follow it.</p>}
      <ul className="pj-tree">
        {g.plans.map((r) => (
          <li key={r.plan.id} data-plan={r.plan.id}>
            <span className="pj-ph">{r.phase}</span>
            <span className="pj-id">{r.plan.id.slice(0, 8)}</span>
            <span className="pj-title">{r.plan.title}</span>
            <span className="muted">· {recsLoaded ? `${nf(r.records)} records` : "records loading"}</span>
            {moving === r.plan.id ? (
              <span className="pj-move">
                <select value={target} onChange={(e) => setTo(e.target.value)} aria-label={`Move ${r.plan.title} to`}>
                  {others.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
                <button className="chip primary" onClick={() => {
                  press("move_plan", { project: target, plan: r.plan }, `Move plan ${r.plan.id.slice(0, 8)} to project ${others.find((p) => p.id === target)?.name ?? target}`);
                  setMoving("");
                }}>Move here</button>
                <button className="chip" onClick={() => setMoving("")}>Cancel</button>
                <span className="muted small">its KB records follow it</span>
              </span>
            ) : (
              <button className="chip" disabled={!others.length} title={others.length ? "Move this plan to another project; its KB records follow it" : "Make another project first"}
                onClick={() => setMoving(r.plan.id)}>Move</button>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
