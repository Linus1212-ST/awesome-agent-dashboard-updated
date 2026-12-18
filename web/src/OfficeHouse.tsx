// The building view: the project's own house seen straight from the front, the crown on top, one storey per floor (plan,
// newest on top), the ground floor and the street at the bottom; each floor's title and short status sit on its glass.
// The owner, 2026-12-16 (question 2a3f912a): "make it like the floors map and see the title with status report which
// simple but enough data is the best"; (question a444bf13) "the floor separator look not too good and match with the
// building"; 2026-12-17 (question 21d4a043): "I want high poly style with very detail building, not just blank like
// this, redo all building with more details and better effect"; then "Build as shown" (question 5a29b22e).
// Pictures: 3D renders of each house (scripts/town/build_fronts.py), cut into pieces (scripts/town/fronts.py) so any
// number of floors stacks: a storey is 9 pieces, its bay tiles across and its piers tile down, in 3 states:
// idle (glass, room dark), work (light on, robots at the desks), closed (blinds down).
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useVersionSteps, type Plan, type PlanStep } from "./data";
import { level } from "./office3d/model";
import { onTod, onWx, setTod, todNow, wxNow, type Tod, type Wx } from "./office3d/styles";
import FRONTS from "./office3d/fronts.json";
import "./office3d/fronts.css";
import "./office-house.css";

type Pic = { x0: number; x1: number; h: number; W: number };
type Front = { P: number; W: number; Wup: number; crown?: Pic; base: Pic; setback?: Pic; signs: number[][]; lamps: number[][]; ink: string };
const HD = FRONTS as unknown as Record<string, Front>;
const PH: Record<string, string> = { explore: "Explore", build: "Build", verify: "Verify", remove: "Remove", optimize: "Optimize", done: "Done", closed: "Closed" };
/** Core's tower steps in above this floor, like the 3D tower in the town. */
const CORE_SETBACK = 14;

export type HouseFloor = { plan: Plan; n: number; xp: number; working: number; waits: number };

function Storey({ f, i, steps, ago, onPick }: { f: HouseFloor; i: number; steps: PlanStep[]; ago: (iso?: string) => string; onPick: (f: HouseFloor, el: HTMLElement) => void }) {
  const p = f.plan, list = useVersionSteps(p.id, p.current) ?? [];
  const state = (id: string) => steps.find((s) => s.stepId === id)?.state;
  const done = list.filter((s) => state(s.id) === "done").length, total = list.length;
  const nowStep = list.find((s) => state(s.id) === "now")?.title, next = list.find((s) => state(s.id) !== "done")?.title;
  const closed = p.status !== "open", lit = f.working > 0, phase = closed ? "closed" : (p.phase ?? "explore");
  const st = lit ? "work" : closed ? "closed" : "idle", pc = total ? Math.round((100 * done) / total) : 0;
  // one short line: state + next step (the owner, 2026-12-17: "the status is too many which need to reduce what will show
  // on the screen", picked "C: short line"); phase, XP, steps count and last change live in the floor itself
  const status = lit ? <><b>● At work</b> · {nowStep || next || "—"}</>
    : closed ? <>Closed</>
    : total && done === total ? <>All done · waits for your check</>
    : <>Idle{next ? <> · next: {next}</> : null}</>;
  return (
    <div className={"st " + st} style={{ ["--i" as string]: i }}>
      <i className="tl" /><i className="t" /><i className="tr" /><i className="l" />
      <div className={"m " + st}>
        <button className="fl" data-plan={p.id} data-n={f.n} title={`Floor ${f.n}`} onClick={(e) => onPick(f, e.currentTarget)}>
          <span className="n">{f.n}</span>
          <span><span className="t" style={{ display: "block" }}>{p.title}</span><span className="s" style={{ display: "block" }}>{status}</span></span>
          <span className="fr" title={`${PH[phase] ?? phase} · ${f.xp} XP · ${done} of ${total} steps · last change ${ago(p.updatedAt)}`}>
            <span className="fbar"><i style={{ width: pc + "%" }} /></span>
            {f.waits > 0 && <span className="fwt">{f.waits} wait{f.waits === 1 ? "s" : ""} for you</span>}
          </span>
        </button>
      </div>
      <i className="r" /><i className="bl" /><i className="b" /><i className="br" />
    </div>
  );
}

function PicBlock({ kind, c }: { kind: string; c?: Pic }) {
  if (!c) return null;
  return <div className={kind} style={{ height: `calc(${c.h.toFixed(3)} * var(--u))` }}><div className="pic" style={{ left: `calc(${(c.x0 + c.W / 2).toFixed(3)} * var(--u))`, width: `calc(${(c.x1 - c.x0).toFixed(3)} * var(--u))` }} /></div>;
}

function Base({ h, hid, name, lvl }: { h: Front; hid: string; name: string; lvl: number }) {
  const c = h.base, txt = [name, `Level ${lvl}`];
  return (
    <>
      <div className="base" style={{ height: `calc(${c.h.toFixed(3)} * var(--u))` }}>
        <div className="pic" style={{ left: `calc(${(c.x0 + c.W / 2).toFixed(3)} * var(--u))`, width: `calc(${(c.x1 - c.x0).toFixed(3)} * var(--u))` }}>
          {h.signs.slice(0, 2).map((s, i) => <b key={i} className="sg" data-sh={s[4]} style={{ left: s[0] + "%", top: s[1] + "%", width: s[2] + "%", height: s[3] + "%", color: h.ink }}>{txt[i]}</b>)}
          {h.lamps.map((l, i) => <i key={i} className={"glow" + (hid === "phetho" ? " fire" : "")} style={{ left: l[0] + "%", top: l[1] + "%", ["--d" as string]: `${i * 0.37}s` }} />)}
        </div>
      </div>
      <div className="capt">{txt.join(" · ")}</div>
    </>
  );
}

/** The house of one project with its floors; hid is the house style (office3d/styles.ts styleOf). */
export function House({ hid, name, floors, steps, ago, onPick, live = false }: { hid: string; name: string; floors: HouseFloor[]; steps: PlanStep[]; ago: (iso?: string) => string;
  onPick: (f: HouseFloor, el: HTMLElement) => void; live?: boolean }) {
  const h = HD[hid] ?? HD.core, id = HD[hid] ? hid : "core";
  const [tod, setT] = useState<Tod>(todNow);
  useEffect(() => onTod(setT), []);
  // T switches noon and night here too, the same as in the town
  useEffect(() => {
    if (live) return; // over the live town the town's own keys switch noon and night
    const key = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null; if (e.ctrlKey || e.metaKey || e.altKey || (el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)))) return;
      if (e.key.toLowerCase() === "t") { e.preventDefault(); setTod(todNow() === "noon" ? "night" : "noon"); }
    };
    document.addEventListener("keydown", key); return () => document.removeEventListener("keydown", key);
  }, [live]);
  const stepsOf = (planId: string) => steps.filter((s) => s.planId === planId);
  const d = [...floors].sort((a, b) => b.n - a.n);
  const lvl = level(floors.reduce((a, f) => a + f.xp, 0)), title = `${name} · ${floors.length} floor${floors.length === 1 ? "" : "s"}`;
  const atWork = floors.filter((f) => f.working > 0).length, waits = floors.reduce((a, f) => a + f.waits, 0);
  const box = useRef<HTMLDivElement>(null);
  // the key is hidden at first; Noon and ? Key sit at the bottom right (the owner, 2026-12-17: "no legend show as default,
  // the noon and ? show at bottom right")
  const [keyOpen, setKeyOpen] = useState(false);
  // sizes: --u = CSS px per model unit (at most 135); each storey's bay width follows its own height (no stretch);
  // the sign text shrinks to fit its plate, and when a sign gets under 13 px the name shows under the house instead
  useLayoutEffect(() => {
    const map = box.current?.querySelector<HTMLElement>(".ow-hdmap"), hd = map?.querySelector<HTMLElement>(".hd");
    if (!map || !hd) return;
    const fit = () => {
      if (!map.clientWidth) return;
      const u = Math.min(135, (map.clientWidth - 16) / (h.W + 0.4)); hd.style.setProperty("--u", u + "px");
      hd.querySelectorAll<HTMLElement>(".st>.m").forEach((m) => (m.parentNode as HTMLElement).style.setProperty("--bw", (m.offsetHeight * 2.8 / 1.2) + "px"));
      let off = false;
      hd.querySelectorAll<HTMLElement>(".sg").forEach((s) => {
        let f = Math.min(Number(s.dataset.sh) * u * 0.62, 40); s.style.fontSize = f + "px";
        while (s.scrollWidth > s.clientWidth + 1 && f > 13) { f -= 1; s.style.fontSize = f + "px"; }
        if (s.scrollWidth > s.clientWidth + 1 || f < 13) off = true;
      });
      hd.classList.toggle("nosigns", off);
    };
    // Office fullscreen: the sky fills the whole screen and the floors scroll under the Office's head; the first floor and
    // the key start below the head (--ow-top: the head's bottom inside the Office)
    const head = box.current?.closest(".ow")?.querySelector<HTMLElement>(":scope > .ow-head");
    const top = () => map.style.setProperty("--ow-top", head ? head.offsetTop + head.offsetHeight + "px" : "0px");
    fit(); top(); const ro = new ResizeObserver(() => { fit(); top(); }); ro.observe(map); ro.observe(hd); if (head) ro.observe(head);
    return () => ro.disconnect();
  }, [hid, floors.length, h]);
  const storeys = (fs: HouseFloor[], from: number) => fs.map((f, i) => <Storey key={f.plan.id} f={f} i={i + from} steps={stepsOf(f.plan.id)} ago={ago} onPick={onPick} />);
  const up = id === "core" ? d.filter((f) => f.n >= CORE_SETBACK) : [], low = id === "core" ? d.filter((f) => f.n < CORE_SETBACK) : d;
  return (
    <div ref={box} className={"ow-fill ow-hdbox" + (tod === "night" ? " night" : "") + (live ? " live" : "")} data-house={id} data-tod={tod}>
      {live ? <WxLayer /> : <div className="ow-hdsky" />}
      <div className="ow-hdmap ow-body" data-scroll="floors" data-floors={floors.length}>
        <div className={`hd h-${id} ${tod}`} style={{ ["--P" as string]: h.P }}>
          {id === "core" ? (
            <>
              <div className="blk" style={{ width: `calc(${h.Wup} * var(--u))` }}><PicBlock kind="crown" c={h.crown} />{storeys(up, 0)}</div>
              <div className="blk" style={{ width: `calc(${h.W} * var(--u))` }}><PicBlock kind="setback" c={h.setback} />{storeys(low, up.length)}<Base h={h} hid={id} name={title} lvl={lvl} /></div>
            </>
          ) : (
            <div className="blk" style={{ width: `calc(${h.W} * var(--u))` }}><PicBlock kind="crown" c={h.crown} />{storeys(low, 0)}<Base h={h} hid={id} name={title} lvl={lvl} /></div>
          )}
        </div>
      </div>
      <div className="ow-keychips">
        {keyOpen && (
          <div className="ow-keypop" role="dialog" aria-label="Key">
            <span><i style={{ background: "#ffd27a" }} />Light on: a session works there</span>
            <span><i style={{ background: tod === "night" ? "#1f2b48" : "#cfe3f2" }} />Glass: idle</span>
            <span><i style={{ background: "#efe6d6" }} />Blinds: closed</span>
            <span>Now: {atWork} at work · {waits} wait for you</span>
          </div>
        )}
        <button className="ow-tod" title="Noon or night (T)" onClick={() => setTod(tod === "noon" ? "night" : "noon")}>{tod === "noon" ? "☀ Noon" : "☾ Night"}</button>
        <button className="ow-tod" aria-expanded={keyOpen} title="What the colours mean" onClick={() => setKeyOpen(!keyOpen)}>? Key</button>
      </div>
    </div>
  );
}

/** Rain or snow over the front, the same as in the town behind it (the owner's pick 2026-12-18: "B. Approved front, live
 * town behind"; the preview: "rain also drawn over the front"). A light 2D layer: streaks or flakes, nothing when clear. */
function WxLayer() {
  const cv = useRef<HTMLCanvasElement>(null);
  const [wx, setW] = useState<Wx>(wxNow);
  useEffect(() => onWx(setW), []);
  useEffect(() => {
    const c = cv.current; if (!c || wx === "clear") return;
    const g = c.getContext("2d")!; let raf = 0;
    const N = 160, d = Array.from({ length: N }, (_, i) => ({ x: (Math.sin(i * 12.99) * 43758.5) % 1, y: (Math.sin(i * 78.23) * 24634.6) % 1, s: 0.6 + ((Math.sin(i * 3.7) * 9173.1) % 1) * 0.4 }));
    const draw = (now: number) => {
      const W = c.clientWidth, H = c.clientHeight; if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
      g.clearRect(0, 0, W, H); const t = now / 1000, snow = wx === "snow";
      g.strokeStyle = "rgba(220, 232, 255, 0.55)"; g.fillStyle = "rgba(255, 255, 255, 0.9)"; g.lineWidth = 1.2; g.beginPath();
      for (const p of d) { const x = ((Math.abs(p.x) + (snow ? Math.sin(t + p.y * 9) * 0.01 : 0)) % 1) * W, y = ((Math.abs(p.y) + t * (snow ? 0.05 : 0.9) * p.s) % 1) * H;
        if (snow) { g.moveTo(x + 2.2 * p.s, y); g.arc(x, y, 2.2 * p.s, 0, Math.PI * 2); } else { g.moveTo(x, y); g.lineTo(x - 3, y + 22 * p.s); } }
      if (snow) g.fill(); else g.stroke();
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw); return () => cancelAnimationFrame(raf);
  }, [wx]);
  return <canvas ref={cv} className="ow-hdwx" aria-hidden="true" />;
}
