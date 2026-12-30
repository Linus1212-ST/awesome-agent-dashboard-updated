// G13 (builder 2; the owner, 2026-12-30: G13 "A. Build in the Office", "B. Office-made controls per gap"): the cost line
// in the ≡ menu (today's $ estimate) and the cost pane: today's tokens and $, this month, the spend by day (points,
// legend and stats always shown, the owner 2026-11-08: "whatever has a graph or chart to display something then the
// points, the legend and the stats must be visible and display the meaning of these thing") and the Report numbers
// (totals, by project, by model) read the same way as the Report tab (reportData.ts useReport, telemetry.ts).
import { useLayoutEffect, useMemo, useRef, useState, type RefObject } from "react";
import { OfficePane } from "./OfficePane";
import { useAllPlans, useProjects, useProjectSettings, useUsage, type Usage } from "./data";
import { useReport } from "./reportData";
import { groupBy, inDays, money, secs, telRows, tok, totals, type Group } from "./telemetry";
import { colorOf, shares, stackStats } from "./chartStats";
import "./office-b2.css";

const today = () => new Date().toLocaleDateString("en-CA");
const usd = (n: number) => "$" + n.toLocaleString("en-US", { minimumFractionDigits: n < 10 ? 2 : 0, maximumFractionDigits: n < 10 ? 2 : 0 });

/** one short line for the ≡ menu: today's cost (the same estimate as the backoffice header: usage of today, list prices) */
export function useCostLine(): string {
  const u = useUsage(1);
  if (!u) return "";
  const t = u.find((x) => x.day === today());
  return `today ${usd(t?.costUsd ?? 0)}`;
}

function Tile({ k, v, tip }: { k: string; v: string; tip?: string }) {
  return <div className="oo-tile" title={tip}><b>{v}</b><span>{k}</span></div>;
}

const SPANS: [number, string][] = [[14, "14 days"], [30, "30 days"], [90, "90 days"]];
const REPORT: [number, string][] = [[1, "Today"], [7, "7 days"], [14, "14 days"]];

export function CostPane({ onClose, onBack }: { onClose: () => void; onBack?: () => void }) {
  const [span, setSpan] = useState(30);
  const usage = useUsage(Math.max(span, 31));
  const day = today(), month = day.slice(0, 8) + "01";
  const t = usage?.find((u) => u.day === day);
  const inMonth = (usage ?? []).filter((u) => u.day >= month);
  const m = inMonth.reduce((a, u) => ({ tok: a.tok + u.total, usd: a.usd + u.costUsd }), { tok: 0, usd: 0 });
  return (
    <OfficePane kind="cost" label="Cost" title="Cost" onClose={onClose} onBack={onBack} wide>
      <div className="oo-part" data-band="info" data-part="today">
        <h4>Today · {day}</h4>
        {usage === null ? <p className="oo-note">Reading the usage</p> : <div className="oo-tiles">
          <Tile k="tokens" v={tok(t?.total ?? 0)} />
          <Tile k="$ est." v={usd(t?.costUsd ?? 0)} tip="list-price estimate; your plan is a subscription, not this bill" />
          <Tile k="sessions" v={String(t?.sessionCount ?? 0)} />
        </div>}
      </div>
      <div className="oo-part" data-band="info" data-part="month">
        <h4>This month · {inMonth.length} days</h4>
        {usage !== null && <div className="oo-tiles">
          <Tile k="tokens" v={tok(m.tok)} />
          <Tile k="$ est." v={usd(m.usd)} tip="list-price estimate" />
          <Tile k="mean a day" v={usd(m.usd / Math.max(1, inMonth.length))} />
        </div>}
      </div>
      <SpendPart usage={usage ?? []} span={span} setSpan={setSpan} read={usage !== null} />
      <ReportPart />
    </OfficePane>
  );
}

/** the drawing's own width in px, so its text keeps its real size on a phone (no shrunk SVG text) */
function useWidth(): [RefObject<HTMLDivElement>, number] {
  const ref = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(0);
  useLayoutEffect(() => {
    const el = ref.current; if (!el) return;
    const put = () => setW(Math.floor(el.clientWidth));
    put(); const ro = new ResizeObserver(put); ro.observe(el); return () => ro.disconnect();
  }, []);
  return [ref, w];
}

/** spend by day: one stacked bar a day by work type or model, a dot on each day's total; legend with each part's sum and share; the stats */
function SpendPart({ usage, span, setSpan, read }: { usage: Usage[]; span: number; setSpan: (n: number) => void; read: boolean }) {
  const [by, setBy] = useState<"workType" | "model">("workType");
  const [ref, W] = useWidth();
  const days = useMemo(() => [...usage].sort((a, b) => a.day.localeCompare(b.day)).slice(-span), [usage, span]);
  const keys = useMemo(() => {
    const sum: Record<string, number> = {};
    for (const d of days) for (const [k, v] of Object.entries(by === "workType" ? d.byWorkType : d.byModel)) sum[k] = (sum[k] ?? 0) + v.costUsd;
    return Object.keys(sum).sort((a, b) => sum[b] - sum[a]);
  }, [days, by]);
  const part = (d: Usage, k: string) => (by === "workType" ? d.byWorkType : d.byModel)[k]?.costUsd ?? 0;
  const rows = days.map((d) => ({ day: d.day, parts: keys.map((k) => part(d, k)), total: keys.reduce((a, k) => a + part(d, k), 0) }));
  const st = stackStats(rows);
  const sums = Object.fromEntries(keys.map((k, i) => [k, rows.reduce((a, r) => a + r.parts[i], 0)]));
  const share = shares(sums);
  const H = 220, L = 58, R = 10, T = 14, B = 28;
  const max = Math.max(0.01, ...rows.map((r) => r.total));
  const bw = W > 0 ? (W - L - R) / Math.max(1, rows.length) : 0;
  const y = (v: number) => T + (1 - v / max) * (H - T - B);
  const every = Math.max(1, Math.ceil(rows.length / Math.max(2, Math.floor((W - L) / 56))));
  const name = (k: string) => (by === "model" ? k.replace(/^claude-/, "") : k);
  return (
    <div className="oo-part" data-band="go" data-part="spend">
      <h4>Spend by day · {rows.length} days</h4>
      <div className="oo-tabs" role="group" aria-label="Spend chart picks">
        {SPANS.map(([n, w]) => <button key={n} className="oo-b oo-st oo-small" aria-pressed={span === n} data-act={"span-" + n} onClick={() => setSpan(n)}>{w}</button>)}
        <button className="oo-b oo-st oo-small" aria-pressed={by === "workType"} data-act="by-work" onClick={() => setBy("workType")}>Work type</button>
        <button className="oo-b oo-st oo-small" aria-pressed={by === "model"} data-act="by-model" onClick={() => setBy("model")}>Model</button>
      </div>
      <div ref={ref} className="ob2-chart">
        {!read ? <p className="oo-note">Reading the usage</p> : rows.length === 0 ? <p className="oo-note">No usage days yet.</p> : W > 0 && (
          <svg width={W} height={H} role="img" aria-label={`spend by day in dollars, by ${by === "model" ? "model" : "work type"}`}>
            <line x1={L} x2={W - R} y1={y(max)} y2={y(max)} className="ob2-grid" /><line x1={L} x2={W - R} y1={y(max / 2)} y2={y(max / 2)} className="ob2-grid" /><line x1={L} x2={W - R} y1={y(0)} y2={y(0)} className="ob2-grid" />
            <text x={L - 6} y={y(max) + 5} textAnchor="end" className="ob2-axis">{usd(max)}</text>
            <text x={L - 6} y={y(max / 2) + 5} textAnchor="end" className="ob2-axis">{usd(max / 2)}</text>
            <text x={L - 6} y={y(0) + 5} textAnchor="end" className="ob2-axis">$0</text>
            {rows.map((r, i) => { let acc = 0; const x0 = L + i * bw + bw * 0.12; return (
              <g key={r.day}><title>{`${r.day}: ${usd(r.total)}\n${keys.map((k, j) => `${name(k)}: ${usd(r.parts[j])}`).join("\n")}`}</title>
                {r.parts.map((v, j) => { const y1 = y(acc + v), y0 = y(acc); acc += v; return v > 0 ? <rect key={j} x={x0} y={y1} width={Math.max(1, bw * 0.76)} height={Math.max(0.5, y0 - y1)} fill={colorOf(j)} opacity={0.75} /> : null; })}
                {i % every === 0 && <text x={x0 + bw * 0.38} y={H - 8} textAnchor="middle" className="ob2-axis">{r.day.slice(5)}</text>}
              </g>); })}
            <polyline fill="none" stroke="var(--fg)" strokeWidth={1.5} points={rows.map((r, i) => `${L + i * bw + bw / 2},${y(r.total)}`).join(" ")} />
            {rows.map((r, i) => <circle key={r.day} cx={L + i * bw + bw / 2} cy={y(r.total)} r={3.5} className="ob2-dot"><title>{`${r.day}: ${usd(r.total)}`}</title></circle>)}
          </svg>
        )}
      </div>
      {rows.length > 0 && <ul className="ob2-legend" data-legend={keys.length}>
        <li><i className="ob2-dotkey" />one dot = one day's total $ est.</li>
        {keys.map((k, j) => <li key={k}><i style={{ background: colorOf(j) }} />{name(k)} · {usd(sums[k])} · {share[k].toFixed(1)}%</li>)}
      </ul>}
      {st && <div className="oo-tiles" data-stats>
        <Tile k="total" v={usd(st.total)} tip={`every day from ${st.from} to ${st.to} added`} />
        <Tile k="mean a day" v={usd(st.mean)} tip={`total divided by ${st.days} days with data`} />
        <Tile k={`highest · ${st.maxDay.slice(5)}`} v={usd(st.max)} tip="the day that spent most" />
        <Tile k={`lowest · ${st.minDay.slice(5)}`} v={usd(st.min)} tip="the day that spent least" />
        <Tile k="days" v={String(st.days)} />
      </div>}
    </div>
  );
}

/** the Report tab's numbers: totals, by project, by model, over today, 7 or 14 days */
function ReportPart() {
  const { runs, error } = useReport(true, 14);
  const plans = useAllPlans(), projects = useProjects(), settings = useProjectSettings();
  const [range, setRange] = useState(7);
  const all = useMemo(() => {
    if (!runs || !plans || !projects) return null;
    const planOf = new Map(plans.map((p) => [p.id, p])), nameOf = new Map(projects.map((p) => [p.id, p.name]));
    return telRows(runs, (r) => { if (!r.planId) return "no plan"; const id = planOf.get(r.planId)?.project || settings?.defaultProject || ""; return nameOf.get(id) ?? (id || "no project"); });
  }, [runs, plans, projects, settings]);
  const rows = all ? inDays(all, range) : [];
  const t = totals(rows);
  return (<>
    <div className="oo-part" data-band="info" data-part="report">
      <h4>Report · {all ? `${t.runs} runs` : "reading"}</h4>
      <div className="oo-tabs" role="group" aria-label="Report range">
        {REPORT.map(([n, w]) => <button key={n} className="oo-b oo-st oo-small" aria-pressed={range === n} data-act={"report-" + n} onClick={() => setRange(n)}>{w}</button>)}
      </div>
      {error && !runs ? <p className="oo-bad">{error}</p> : !all ? <p className="oo-note">Reading the runs of the last 14 days</p> : <div className="oo-tiles">
        <Tile k="runs" v={String(t.runs)} tip={`${t.bad} failed or lost · ${t.noTel} with no numbers`} />
        <Tile k="failed" v={String(t.bad)} />
        <Tile k="tokens out" v={tok(t.out)} />
        <Tile k="in, new" v={tok(t.inNew)} />
        <Tile k="in, cached" v={tok(t.cached)} />
        <Tile k="tool calls" v={tok(t.tools)} />
        <Tile k="first reply" v={t.replyN ? secs(t.reply) : "no data"} tip="middle run: time to the first whole reply" />
        <Tile k="cost" v={money(t.cost)} />
      </div>}
    </div>
    {all && <GroupPart title="By project" rows={groupBy(rows, "project")} part="by-project" />}
    {all && <GroupPart title="By model" rows={groupBy(rows, "model")} part="by-model" />}
  </>);
}

function GroupPart({ title, rows, part }: { title: string; rows: Group[]; part: string }) {
  const [n, setN] = useState(10);
  return (
    <div className="oo-part" data-band="hold" data-part={part}>
      <h4>{title} · {rows.length}</h4>
      {rows.length === 0 && <p className="oo-note">No run in this range.</p>}
      {rows.slice(0, n).map((g) => (
        <div key={g.key} className="oo-row ob2-group">
          <div><b>{g.key}</b><br /><em>{g.runs} runs · out {tok(g.out)} · in new {tok(g.inNew)} · cached {tok(g.cached)} · tools {tok(g.tools)}{g.replyN ? ` · first reply ${secs(g.reply)}` : ""}</em></div>
          <div className="ob2-money">{money(g.cost)}</div>
        </div>
      ))}
      {rows.length > n && <button className="oo-b oo-st ob2-more" onClick={() => setN(n + 10)}>Show 10 more · {rows.length - n} left</button>}
    </div>
  );
}
