// Settings, group "Projects and jobs" (plan 54825b10 s4, part 2 of the approved preview; the owner, 2026-12-16: "make 5$
// as first cost cap, also show me where to config this setting"): the default project and the cost cap of a big job.
// Saved on the bridge (settings/projects) through an owner command, so every browser and the phone see the same value.
import { useEffect, useState } from "react";
import { useCommand, useProjectSettings, useProjects, type Project, type ProjectSettings } from "./data";
import { useBridges } from "./runTarget";
import { COST_CAP, capOf, defaultOf, inUse, sendProjects, usd2, type ProjectOp } from "./projectData";

export function ProjectsAndJobs() {
  const projects = useProjects(), settings = useProjectSettings();
  const bridges = useBridges();
  const [sent, setSent] = useState<{ id: string; what: string } | null>(null);
  const [error, setError] = useState("");
  const cmd = useCommand(sent?.id ?? "");
  const host = (bridges.find((b) => b.online) ?? bridges[0])?.name ?? "";
  const press = (op: ProjectOp, on: { project?: string; value?: number }, words: string) => {
    if (!host) return setError("No bridge is on: the setting cannot be saved now.");
    setError("");
    sendProjects(host, op, on, words).then((id) => setSent({ id, what: words }), (e) => setError(String((e as { code?: string }).code ?? e)));
  };
  if (!projects || settings === undefined) return <p className="muted small" aria-busy="true">Loading projects</p>;
  const refused = cmd?.status === "failed" ? `${sent?.what}: refused. ${cmd.error ?? ""}` : "";
  return <ProjectsAndJobsBody projects={projects} settings={settings} press={press} error={error || refused} />;
}

// The drawn rows, from plain values (tests/projectCards.test.ts)
export function ProjectsAndJobsBody({ projects, settings, press, error }: {
  projects: Project[]; settings: ProjectSettings | null; press: (op: ProjectOp, on: { project?: string; value?: number }, words: string) => void; error?: string;
}) {
  const saved = Number(settings?.costCap) > 0 ? Number(settings?.costCap) : COST_CAP;
  const [cap, setCap] = useState(saved.toFixed(2));
  useEffect(() => { setCap(saved.toFixed(2)); }, [saved]); // the bridge's value, also after another browser changed it
  const next = capOf(cap);
  const fallback = defaultOf(settings, projects);
  return (
    <div data-set-projects>
      <div className="set-row">
        <div className="set-what"><b>Default project</b><span className="small muted guide">A new plan with no project goes here</span></div>
        <div className="set-ctl">
          <select value={fallback} aria-label="Default project"
            onChange={(e) => press("set_default", { project: e.target.value }, `Set default project ${projects.find((p) => p.id === e.target.value)?.name ?? e.target.value}`)}>
            {inUse(projects).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </div>
      </div>
      <div className="set-row">
        <div className="set-what"><b>Cost cap per big job</b><span className="small muted guide">First value $5; a big job stops at it and asks you; each job can set its own when it starts</span></div>
        <div className="set-ctl">
          <input type="text" inputMode="decimal" size={6} value={cap} aria-label="Cost cap per big job in dollars" onChange={(e) => setCap(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && next != null && next !== saved) press("set_cost_cap", { value: next }, `Set the big job cost cap to ${usd2(next)}`); }} />
          <span>$</span>
          <button className="chip primary" disabled={next == null || next === saved} onClick={() => next != null && press("set_cost_cap", { value: next }, `Set the big job cost cap to ${usd2(next)}`)}>Save cap</button>
          <span className="stat" data-cap-now>now {usd2(saved)}</span>
          {next == null && <span className="bad small" role="alert">The cost cap is more than $0 and at most $1000.</span>}
        </div>
      </div>
      {error && <p className="bad small" role="alert" data-refused>{error}</p>}
      <p className="small muted guide">Saved on the bridge, so every browser and the phone see the same value. Projects themselves are made, renamed and deleted on the Projects tab.</p>
    </div>
  );
}
