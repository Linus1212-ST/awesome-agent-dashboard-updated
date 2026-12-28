// The big job card on Runs (plan 54825b10 s4, part 4 of the approved preview; the owner, 2026-12-16: "Build as shown"):
// one card per big job (bridge bigjob.py), a row per part with its mode, files, state and cost, then the job's cost of
// its cap. Stop while it goes on; at the cap (or a part failed twice) the job asks: Go on with a new cap, or Stop.
import { useState } from "react";
import { Section } from "./Section";
import { useCommand, useProjectSettings } from "./data";
import { CONTEXT_LIMIT, jobParts, partMode, partState, sendBigJob, sortJobs, usd2, capOf, type BigJob } from "./projectData";

const STATE: Record<BigJob["state"], string> = { on: "on", asks: "asks you", done: "done", stopped: "stopped" };
const CLASS: Record<BigJob["state"], string> = { on: "running", asks: "waiting", done: "done", stopped: "stopped" };

export function BigJobList({ jobs }: { jobs: BigJob[] | null }) {
  const limit = useProjectSettings()?.contextLimit || CONTEXT_LIMIT;
  const [sent, setSent] = useState<{ id: string; what: string } | null>(null);
  const [error, setError] = useState("");
  const cmd = useCommand(sent?.id ?? "");
  const press = (j: BigJob, op: "go_on" | "stop", cap: number | null) => {
    const what = op === "stop" ? `Stop big job ${j.title}` : `Go on with big job ${j.title}, cap ${usd2(cap ?? j.cap)}`;
    setError("");
    sendBigJob(j.machine, op, j.id, cap, what).then((id) => setSent({ id, what }), (e) => setError(String((e as { code?: string }).code ?? e)));
  };
  const refused = cmd?.status === "failed" ? `${sent?.what}: refused. ${cmd.error ?? ""}` : "";
  return <BigJobsBody jobs={jobs} limit={limit} press={press} error={error || refused} />;
}

// The drawn cards, from plain values (tests/projectCards.test.ts)
export function BigJobsBody({ jobs, limit = CONTEXT_LIMIT, press, error }: {
  jobs: BigJob[] | null; limit?: number; press: (j: BigJob, op: "go_on" | "stop", cap: number | null) => void; error?: string;
}) {
  const rows = sortJobs(jobs ?? []);
  const going = rows.filter((j) => j.state === "on").length, asking = rows.filter((j) => j.state === "asks").length;
  return (
    <Section id="runs.bigjobs" title="Big jobs" extra={jobs === null ? "loading" : going || asking ? `${going} going, ${asking} ask you, ${rows.length} shown` : rows.length}>
      {jobs !== null && rows.length === 0 && <p className="muted small">None yet.<span className="guide"> A manager session starts one with job_plan: parts in fresh sessions, a handoff after each, under the cost cap from Settings.</span></p>}
      {error && <p className="bad small" role="alert" data-refused>{error}</p>}
      {rows.map((j) => <JobCard key={j.id} j={j} limit={limit} press={press} />)}
    </Section>
  );
}

function JobCard({ j, limit, press }: { j: BigJob; limit: number; press: (j: BigJob, op: "go_on" | "stop", cap: number | null) => void }) {
  const [cap, setCap] = useState(String((j.cap * 2).toFixed(2)));
  const next = capOf(cap);
  const parts = jobParts(j);
  return (
    <Section id={"bigjob." + j.id} open={j.state === "on" || j.state === "asks"}
      title={<span className="run-head"><span className={"status " + CLASS[j.state]}>{STATE[j.state]}</span><span>{j.title}</span></span>}
      extra={`${usd2(j.costUsd)} of ${usd2(j.cap)}`}>
      <div data-bigjob={j.id}>
        <table className="bj-table">
          <thead><tr><th>Part</th><th>Mode</th><th>Files</th><th>State</th><th>Cost</th></tr></thead>
          <tbody>
            {parts.map((p) => (
              <tr key={p.id} data-part={p.id}>
                <td data-th="Part">{p.id}: {p.title}</td>
                <td data-th="Mode">{partMode(p, limit)}{p.heavy ? " · heavy, alone" : ""}</td>
                <td data-th="Files">{p.files.length ? p.files.map((f) => <code key={f} className="bj-file">{f}</code>) : <span className="muted">none named</span>}</td>
                <td data-th="State" title={p.handoff || undefined}>{partState(p, j)}</td>
                <td data-th="Cost">{p.costUsd ? usd2(p.costUsd) : "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="bj-foot">
          Job cost <b>{usd2(j.costUsd)} of {usd2(j.cap)}</b> · state {STATE[j.state]}
          {j.planId ? ` · plan ${j.planId.slice(0, 8)}` : ""}{j.machine ? ` · on ${j.machine}` : ""}
        </p>
        {j.state === "asks" && (
          <div className="pj-bar" data-asks>
            <span className="bad">{j.asks || "The job asks you."}</span>
            <label className="small">New cap $ <input type="text" inputMode="decimal" size={6} value={cap} onChange={(e) => setCap(e.target.value)} aria-label="New cost cap in dollars" /></label>
            <button className="chip primary" disabled={next == null} title={next == null ? "The cost cap is more than $0 and at most $1000." : undefined} onClick={() => press(j, "go_on", next)}>Go on</button>
            <button className="chip pj-del" onClick={() => press(j, "stop", null)}>Stop</button>
          </div>
        )}
        {j.state === "on" && <div className="pj-bar"><button className="chip pj-del" onClick={() => press(j, "stop", null)}>Stop</button><span className="muted small guide">at the cap the job stops and asks you: Go on (new cap) or Stop</span></div>}
      </div>
    </Section>
  );
}
