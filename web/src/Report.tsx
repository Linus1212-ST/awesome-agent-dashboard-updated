// The Report tab (the owner, 2026-12-23: "I want a report page for this, and the /rp will report this too."; the
// preview he picked: "A. Build both as shown, push"): each run's own numbers (tel, written by the bridge when the run
// ends) over today, 7 days or 14 days. Search and filters on top, every section folds with its count, each chart shows
// its points, its legend and its stats, runs newest first, 10 at a time. The numbers stay inside the dashboard.
import { useMemo, useState } from "react";
import { ListFilter, typedInto, useListFilter } from "./ListFilter";
import { hitsOf, wordsOf } from "./filter";
import { reportFields } from "./filterFields";
import { useEndLoad } from "./endLoad";
import { useAllPlans, useProjectSettings, useProjects } from "./data";
import { useReport } from "./reportData";
import { cutAt, nf } from "./fmt";
import { Section } from "./Section";
import { find, groupBy, inDays, money, secs, telRows, tok, totals, whenOf, type Group, type TelRow } from "./telemetry";

const RANGES = [[1, "Today"], [7, "7 days"], [14, "14 days"]] as const;
const CLIP = 56; // one line, cut at a word the owner, 2026-12-28: "the text in all area I see mostly no need display so first is optimize it"; his pick on the preview: "A. Build all as shown"
const head = (title: string, n: number) => <>{title} <span className="count">{nf(n)}</span></>;
const tone = (s: string) => (s === "done" ? "rep-ok" : s === "stopped" ? "rep-warn" : "rep-bad");

// the end row of the runs table: a button that also loads the next 10 when a scroll brings it on screen (endLoad.ts)
function LoadRuns({ left, shown, more }: { left: number; shown: number; more: () => void }) {
  const end = useEndLoad<HTMLButtonElement>(more, true, shown);
  return <button ref={end} type="button" className="rep-load" onClick={more}>Load 10 more ({nf(left)} left)</button>;
}
// a long task shows its first words and a Show more button that opens the rest (W2: no cut text)
function Task({ text, more }: { text: string; more?: boolean }) {
  const [open, setOpen] = useState(false);
  const rest = more ? <span className="muted"> (the whole text is on the Runs tab)</span> : null;
  if (text.length <= CLIP + 6 || open) return <>{text}{rest}</>;
  return <>{cutAt(text, CLIP)} <button type="button" className="rep-more-text" onClick={() => setOpen(true)}>Show more</button></>;
}

type Pt = { x: string; y: number; tip: string; bad?: boolean };
// one series, its points always drawn; join: a line through them (days); mid: a dashed line at that value
function Chart({ pts, label, fmt, color, join, mid, narrow }: { pts: Pt[]; label: string; fmt: (v: number) => string; color: string; join?: boolean; mid?: number | null; narrow: boolean }) {
  const W = narrow ? 430 : 900, H = 300, L = narrow ? 58 : 70, R = 14, T = 14, B = 46, F = narrow ? 18 : 15;
  const max = Math.max(1, ...pts.map((p) => p.y));
  const X = (i: number) => L + (pts.length < 2 ? (W - L - R) / 2 : (i * (W - L - R)) / (pts.length - 1));
  const Y = (v: number) => T + (H - T - B) * (1 - v / max);
  const step = Math.max(1, Math.ceil(pts.length / (narrow ? 4 : 7)));
  return (
    <svg className="rep-chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label}>
      {[0, 1, 2, 3, 4].map((g) => { const v = (max * g) / 4; return (
        <g key={g}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} className="rep-grid" /><text x={L - 6} y={Y(v) + 5} fontSize={F} textAnchor="end">{fmt(v)}</text></g>
      ); })}
      {mid != null && <line x1={L} x2={W - R} y1={Y(Math.min(mid, max))} y2={Y(Math.min(mid, max))} className="rep-mid" />}
      {join && <polyline fill="none" stroke={color} strokeWidth={2.5} points={pts.map((p, i) => `${X(i)},${Y(p.y)}`).join(" ")} />}
      {pts.map((p, i) => <circle key={i} cx={X(i)} cy={Y(p.y)} r={join ? 5 : 3.5} fill={p.bad ? "var(--bad)" : color}><title>{p.tip}</title></circle>)}
      {join && pts.map((p, i) => i % step === 0 && <text key={i} x={X(i)} y={H - 22} fontSize={F} textAnchor="middle">{p.x}</text>)}
      {!join && pts.length > 0 && <><text x={L} y={H - 22} fontSize={F}>{pts[0].x}</text><text x={W - R} y={H - 22} fontSize={F} textAnchor="end">{pts[pts.length - 1].x}</text></>}
    </svg>
  );
}

function GroupTable({ rows, name, short }: { rows: Group[]; name: string; short?: boolean }) {
  return (<>
    <div className="rep-gcards">{rows.map((g) => (
      <div className="rep-card" key={g.key}>
        <div className="tt">{short ? g.key.slice(5) : g.key}</div>
        <div className="kv">
          <span>runs <b>{nf(g.runs)}</b></span><span>out <b>{tok(g.out)}</b></span><span>in new <b>{tok(g.inNew)}</b></span><span>cached <b>{tok(g.cached)}</b></span>
          <span>tools <b>{tok(g.tools)}</b></span><span>first reply <b>{g.replyN ? secs(g.reply) : "none"}</b></span><span>cost <b>{money(g.cost)}</b></span>
        </div>
      </div>
    ))}</div>
    <table className="rep-table rep-groups">
      <thead><tr><th>{name}</th><th>Runs</th><th>Out</th><th>In new</th><th>Cached</th><th>Tools</th><th>First reply</th><th>Cost</th></tr></thead>
      <tbody>{rows.map((g) => (
        <tr key={g.key}><td>{short ? g.key.slice(5) : g.key}</td><td>{nf(g.runs)}</td><td>{tok(g.out)}</td><td>{tok(g.inNew)}</td><td>{tok(g.cached)}</td><td>{tok(g.tools)}</td><td>{g.replyN ? secs(g.reply) : ""}</td><td>{money(g.cost)}</td></tr>
      ))}</tbody>
    </table>
  </>);
}

const reportText = (r: { title: string; id: string; project: string; model: string }) => `${r.title} ${r.id} ${r.project} ${r.model}`;
export function ReportView() {
  const { runs, error } = useReport(true, 14);
  const plans = useAllPlans();
  const projects = useProjects();
  const settings = useProjectSettings();
  const [range, setRange] = useState<number>(7);
  const [q, setQ] = useState("");
  // the list filter (the owner, 2026-12-28; it takes the place of the three one-value selects): many projects, models,
  // states, days and costs at once
  const lf = useListFilter("report");
  const fields = useMemo(reportFields, []);
  const [shown, setShown] = useState(10);
  const narrow = typeof window !== "undefined" && window.innerWidth < 700;

  const all = useMemo(() => {
    if (!runs || !plans || !projects) return null;
    const planOf = new Map(plans.map((p) => [p.id, p]));
    const nameOf = new Map(projects.map((p) => [p.id, p.name]));
    return telRows(runs, (r) => {
      if (!r.planId) return "no plan";
      const id = planOf.get(r.planId)?.project || settings?.defaultProject || "";
      return nameOf.get(id) ?? (id || "no project");
    });
  }, [runs, plans, projects, settings]);
  if (error && !runs) return <section className="card" data-report data-report-error><h1>Report</h1><p className="rep-bad">{error}</p></section>;
  if (!all) return <section className="card" data-report>Loading the runs of the last 14 days</section>;

  const ranged = inDays(all, range);
  const rows = find(hitsOf(ranged, fields, lf.picks), { q: wordsOf(q, fields).join(" ") });
  const t = totals(rows);
  const days = groupBy(rows, "day"), byProject = groupBy(rows, "project"), byModel = groupBy(rows, "model");
  const outs = days.map((d) => d.out);
  const timed = rows.filter((r) => r.reply != null).reverse();
  const page = rows.slice(0, shown);

  return (
    <section data-report className="report">
      <h1>Report</h1>
      <div className="rep-bar">
        <input value={q} onChange={(e) => { setQ(typedInto(lf, fields, ranged)(e.target.value)); setShown(10); }} placeholder="Search a task, a run id, a project" aria-label="Search the runs" />
      </div>
      <ListFilter f={lf} fields={fields} rows={ranged} what="runs" q={q} onQ={setQ} text={reportText} />
      <div className="rep-bar">
        {RANGES.map(([d, name]) => <button key={d} type="button" className={"pill" + (range === d ? " on" : "")} aria-pressed={range === d} onClick={() => { setRange(d); setShown(10); }}>{name}</button>)}
      </div>

      <Section id="report.totals" title={head("Totals: runs", t.runs)}>
        <div className="rep-stats">
          <div><b>{nf(t.runs)}</b><span>Runs</span><span>{t.bad} failed or lost · {t.noTel} with no numbers</span></div>
          <div><b>{tok(t.out)}</b><span>Tokens out</span></div>
          <div><b>{tok(t.inNew)}</b><span>Tokens in, new</span></div>
          <div><b>{tok(t.cached)}</b><span>Tokens in, cached</span></div>
          <div><b>{tok(t.tools)}</b><span>Tool calls</span><span>{tok(t.calls)} model calls</span></div>
          <div className={t.replyN ? "" : "none"}><b>{t.replyN ? secs(t.reply) : "no data yet"}</b><span>First reply</span><span>{t.replyN ? `middle run · slow 1 in 10: ${secs(t.replySlow)}` : "the first whole reply message of a run"}</span></div>
          <div className={t.chunkN ? "" : "none"}><b>{t.chunkN ? secs(t.chunk) : "no data yet"}</b><span>First chunk</span><span>{t.chunkN ? `middle of ${nf(t.chunkN)} runs · slow 1 in 10: ${secs(t.chunkSlow)}` : "measured on runs after the bridge restart; older runs cannot be filled"}</span></div>
          <div><b>{money(t.cost)}</b><span>Cost</span></div>
        </div>
      </Section>

      <Section id="report.days" title={head("Tokens out per day: days", days.length)}>
        <Chart narrow={narrow} join label="Tokens out per day" fmt={tok} color="var(--accent)" pts={days.map((d) => ({ x: d.key.slice(5), y: d.out, tip: `${d.key}: ${tok(d.out)} tokens out in ${d.runs} runs` }))} />
        <div className="rep-legend">
          <span><i style={{ background: "var(--accent)" }} />one point = one day, tokens the model wrote</span>
          <span>total {tok(t.out)}</span><span>mean per day {tok(Math.round(t.out / Math.max(1, days.length)))}</span><span>highest day {tok(Math.max(0, ...outs))}</span>
        </div>
        <GroupTable rows={[...days].reverse()} name="Day" short />
      </Section>

      <Section id="report.reply" title={head("First reply time: runs", timed.length)}>
        <Chart narrow={narrow} label="First reply time per run" fmt={(v) => `${Math.round(v)} s`} color="var(--second)" mid={t.reply != null ? t.reply / 1000 : null}
          pts={timed.map((r) => ({ x: r.day.slice(5), y: Math.min(r.reply!, 120000) / 1000, bad: r.reply! > 60000, tip: `${whenOf(r.end)} ${secs(r.reply)}: ${r.title}` }))} />
        <div className="rep-legend">
          <span><i style={{ background: "var(--second)" }} />one point = one run, oldest left</span>
          <span><i style={{ background: "var(--bad)" }} />over 60 s (drawn at most at 120 s)</span>
          <span><i className="dash" />middle run {secs(t.reply)}</span>
          <span>slow 1 in 10: {secs(t.replySlow)}</span><span>slowest {secs(t.replyMax)}</span><span>{nf(t.replyN)} runs</span>
        </div>
      </Section>

      <Section id="report.projects" title={head("By project", byProject.length)} open={false}><GroupTable rows={byProject} name="Project" /></Section>
      <Section id="report.models" title={head("By model", byModel.length)} open={false}><GroupTable rows={byModel} name="Model" /></Section>

      <Section id="report.runs" title={head("Runs, newest first", rows.length)}>
        <table className="rep-table rep-runs">
          <thead><tr><th>Ended</th><th className="l">Task</th><th>Model</th><th>Out</th><th>In new</th><th>Cached</th><th>Tools</th><th>First reply</th><th>First chunk</th><th>Cost</th><th>State</th></tr></thead>
          <tbody>{page.map((r) => (
            <tr key={r.id}>
              <td className="nw">{whenOf(r.end)}</td><td className="t"><Task text={r.title} more={r.more} /> <span className="muted">{r.project}</span></td><td className="nw">{r.model}</td>
              {r.has ? <><td>{tok(r.out)}</td><td>{tok(r.inNew)}</td><td>{tok(r.cached)}</td><td>{r.tools}</td><td>{r.reply != null ? secs(r.reply) : ""}</td></> : <td colSpan={5} className="muted l">no numbers</td>}
              <td className="muted">{r.chunk != null ? secs(r.chunk) : "not yet"}</td><td>{money(r.cost)}</td><td className={tone(r.status)}>{r.status}</td>
            </tr>
          ))}</tbody>
        </table>
        <div className="rep-cards">{page.map((r) => <RunCard key={r.id} r={r} />)}</div>
        {rows.length > shown
          ? <LoadRuns left={rows.length - shown} shown={shown} more={() => setShown((n) => n + 10)} />
          : <div className="muted small">no older run in this range</div>}
      </Section>
    </section>
  );
}

function RunCard({ r }: { r: TelRow }) {
  return (
    <div className="rep-card">
      <div className="tt"><Task text={r.title} more={r.more} /></div>
      <div className="kv">
        <span>{whenOf(r.end)}</span><span className={tone(r.status)}>{r.status} · {r.project}</span>
        {r.has ? <><span>out <b>{tok(r.out)}</b></span><span>in new <b>{tok(r.inNew)}</b></span><span>cached <b>{tok(r.cached)}</b></span><span>tools <b>{r.tools}</b></span><span>first reply <b>{r.reply != null ? secs(r.reply) : "none"}</b></span></> : <span>no numbers</span>}
        <span>first chunk <b>{r.chunk != null ? secs(r.chunk) : "not yet"}</b></span><span>cost <b>{money(r.cost)}</b></span><span>{r.model}</span>
      </div>
    </div>
  );
}
