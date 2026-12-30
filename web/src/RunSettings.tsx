// The settings of a run. The owner (2026-12-26): "the run setting need to move to setting page": drawn in the Settings tab,
// group "Runs" (it was under the lists of the Runs tab). Its own file, so Settings does not pull in the Runs tab code.
import { useEffect, useState } from "react";
import { FRESH_OVER, MAIN_ORDER, STUCK_MINUTES, SUB_MAX, SUB_MODELS, SUB_RULE, helperList, setRunMode, setRunPrefs, useRunMode, useRunPrefs, type RunPrefs, type SubAgents } from "./data";
import { BridgeSettings } from "./runTarget";

// One switch for every run the dashboard sends: starts, plans, messages and late answers.
export function ModeSwitch() {
  const mode = useRunMode();
  const prefs = useRunPrefs();
  if (!mode) return null;
  return (
    <div className="mode-switch">
      <span className="label">Approvals</span>
      <button className={mode === "manual" ? "tab on" : "tab"} onClick={() => setRunMode("manual")}>Manual</button>
      <button className={mode === "auto" ? "tab on" : "tab"} onClick={() => setRunMode("auto")}>Auto</button>
      <span className="label">Auto delete</span>
      <button className={prefs?.autoDelete ? "tab on" : "tab"} onClick={() => setRunPrefs({ autoDelete: true })}
        title="On: in Auto, a delete runs without asking you; Claude's own auto check decides it. Money still asks.">On</button>
      <button className={prefs?.autoDelete ? "tab" : "tab on"} onClick={() => setRunPrefs({ autoDelete: false })}
        title="Off: every delete asks you in the inbox, Auto or Manual">Off</button>
      <span className="label">Fresh with a handoff over</span>
      <select value={prefs?.freshOver ?? 300000} onChange={(e) => setRunPrefs({ freshOver: Number(e.target.value) })} aria-label="fresh session over"
        title="A message to a session whose context is over this size goes to a fresh session with a handoff: faster turns, less of your 5-hour window">
        {FRESH_OVER.map(([k, n]) => <option key={k} value={k}>{n}</option>)}
      </select>
      <span className="label">Stuck call after</span>
      <select value={prefs?.stuckMinutes ?? 5} onChange={(e) => setRunPrefs({ stuckMinutes: Number(e.target.value) })} aria-label="stuck call limit"
        title="A tool call open longer than this is flagged on its run and pushed to your phone">
        {STUCK_MINUTES.map((m) => <option key={m} value={m}>{m} min</option>)}
      </select>
      <span className="label">Each bridge</span>
      <BridgeSettings />
      <span className="muted small guide">Each bridge's picks apply to its runs unless a message picks its own. Over the size, a message starts fresh with a handoff.</span>
      <span className="muted small">
        {mode === "auto"
          ? "Auto: Claude Code approves most steps, the inbox gets the rest."
          : "Manual: every approval comes to the inbox."}
      </span>
    </div>
  );
}

// The sub agents of a session: the last group of Runs, on its own lines. The owner, 2026-12-30: "the sub agent group I
// need it is the last group in Runs setting not append in the same line, and I can config the numbers with the runs
// and models like I type in prompt previously so next time I can change manually." His prompt (2026-12-29): "max 3 sub
// agents as Opus to do the hand work and implement, max 1 more sub agent as Fable to do the thinking". The hook (bridge
// agentcap.py) reads the switch, the numbers and the models on every call, so a change applies to running sessions too.
const KINDS: ["hand" | "think", string, string][] = [
  ["hand", "Hand work", "Sub agents that build and do the hand work"],
  ["think", "Thinking", "A second brain, only when the main agent has a clear goal for a separate think job"],
];
const nameOf = (m: string) => SUB_MODELS.find(([k]) => k === m)?.[1] ?? m;
export function subAgentLine(on: boolean, s: SubAgents): string {
  if (!on) return "Off: sub agents are not limited.";
  return `On: the main agent on ${s.main.map(nameOf).join(" or ")}; at most ${s.hand.max} on ${nameOf(s.hand.model)} for the hand work and ${s.think.max} on ${nameOf(s.think.model)} for the thinking, at one time in a session.`;
}
export function SubAgentSettings() {
  const prefs = useRunPrefs();
  return prefs ? <SubAgentFields prefs={prefs} /> : null;
}
function SubAgentFields({ prefs }: { prefs: RunPrefs }) {
  const on = prefs.subAgentCap !== false;
  const s = prefs.subAgents;
  const save = (kind: "hand" | "think", p: Partial<{ max: number; model: string }>) =>
    setRunPrefs({ subAgents: { ...s, [kind]: { ...s[kind], ...p } } });
  const same = s.hand.model === s.think.model;
  // Main agent: a tap turns one model on or off; the last one stays (no model would refuse every session)
  const flip = (m: string) => {
    const main = s.main.includes(m) ? s.main.filter((x) => x !== m) : [...s.main, m];
    if (main.length) void setRunPrefs({ subAgents: { ...s, main: MAIN_ORDER.filter((k) => main.includes(k)) } });
  };
  // Get-data helpers: typed as names, saved on Enter or on leaving the field
  const saved = s.helpers.join(", ");
  const [text, setText] = useState(saved);
  useEffect(() => setText(saved), [saved]);
  const typed = helperList(text);
  const keep = () => { if (typed.ok.join(", ") !== saved) void setRunPrefs({ subAgents: { ...s, helpers: typed.ok } }); else setText(saved); };
  const changed = JSON.stringify(s) !== JSON.stringify(SUB_RULE);
  return (
    <div className="sub-agents" data-mark="sub-agents">
      <h4 className="sub-agents-head">Sub agents</h4>
      <div className="sub-agents-row">
        <span className="label">Cap</span>
        <button className={on ? "tab on" : "tab"} data-subcap="on" onClick={() => setRunPrefs({ subAgentCap: true })}
          title="On: the numbers below are held by the hook; the Workflow tool is locked">On</button>
        <button className={on ? "tab" : "tab on"} data-subcap="off" onClick={() => setRunPrefs({ subAgentCap: false })}
          title="Off: sub agents are not limited">Off</button>
      </div>
      <div className="sub-agents-row" data-submain title="The models a session's main agent may run on; on another model its sub agent calls are refused">
        <span className="label">Main agent</span>
        <span>runs on</span>
        {MAIN_ORDER.map((m) => (
          <button key={m} className={s.main.includes(m) ? "tab on" : "tab"} data-main={m} aria-pressed={s.main.includes(m)}
            disabled={s.main.length === 1 && s.main[0] === m} onClick={() => flip(m)}>{nameOf(m)}</button>
        ))}
      </div>
      {KINDS.map(([kind, name, tip]) => (
        <div className="sub-agents-row" key={kind} data-subkind={kind} title={tip}>
          <span className="label">{name}</span>
          <span>at most</span>
          <select value={s[kind].max} aria-label={`${name}: how many sub agents`} onChange={(e) => save(kind, { max: Number(e.target.value) })}>
            {Array.from({ length: SUB_MAX + 1 }, (_, n) => <option key={n} value={n}>{n}</option>)}
          </select>
          <span>sub agents on</span>
          <select value={s[kind].model} aria-label={`${name}: which model`} onChange={(e) => save(kind, { model: e.target.value })}>
            {SUB_MODELS.map(([m, n]) => <option key={m} value={m}>{n}</option>)}
          </select>
        </div>
      ))}
      <div className="sub-agents-row" data-subhelpers title="Agent types that only get data (search files, read a web page): they may run on any model and take a hand-work place">
        <span className="label">Get-data helpers</span>
        <input type="text" value={text} aria-label="get-data helper agent types" spellCheck={false} placeholder="none"
          onChange={(e) => setText(e.target.value)} onBlur={keep}
          onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} />
      </div>
      {typed.bad.length > 0 && <span className="warn-text small" data-subbad>Not a type name, left out: {typed.bad.join(", ")}</span>}
      {changed && (
        <div className="sub-agents-row">
          <button className="link" data-subrule onClick={() => setRunPrefs({ subAgents: SUB_RULE })}>Back to the rule: Fable or Opus, 3 on Opus, 1 on Fable, Explore and web-fetch</button>
        </div>
      )}
      <span className="muted small" data-subline>{subAgentLine(on, s)}</span>
      {same && <span className="warn-text small">Both kinds use {nameOf(s.hand.model)}: every sub agent counts as hand work, the thinking number is not used.</span>}
      <span className="muted small guide">The main agent thinks first; on another model its sub agent calls are refused. A get-data helper{s.helpers.length ? ` (${s.helpers.join(", ")})` : " (none set)"} may run on any model and takes a hand-work place. The Workflow tool is locked while the cap is on.</span>
    </div>
  );
}
