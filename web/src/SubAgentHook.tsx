import { useCallback, useEffect, useState } from "react";
import { postTo, type Box } from "./bridge";
import { Section } from "./Section";

// The sub agent hook of one box (bridge agentcap.py, POST /hooks). The owner, 2026-12-30: "Create the copy button in
// right panel first." The hook refuses a 4th Opus sub agent and a 2nd Fable sub agent in one session and locks the
// Workflow tool; this section shows whether this box's Claude settings hold it, and copies it there after one confirm
// tap. The switch itself is meta/runs subAgentCap (Settings, Runs), read by the hook on every call.

export type HookState = { file: string; command: string; installed: boolean; missing: string[]; other: string[]; on: boolean;
  maxHand: number; maxThink: number; handModel?: string; thinkModel?: string; mainModels?: string[]; helpers: string[]; error: string };
const cap = (m: string) => m.charAt(0).toUpperCase() + m.slice(1);
export const OLD_BRIDGE = "This box's bridge is older: update and restart it, then copy.";

// The header word, read at a glance (the owner reads the header, not the body).
export function hookHeader(st: HookState | null, old: boolean, error: string): string {
  if (old) return "bridge too old";
  if (!st) return error ? "not read" : "reading";
  if (st.installed) return "copied";
  return (st.other ?? []).length ? "older copy" : "not copied";
}

export function HookBody({ box, st, old, error, ask, busy, onAsk, onCopy, onCancel }: {
  box: string; st: HookState | null; old: boolean; error: string; ask: boolean; busy: boolean;
  onAsk: () => void; onCopy: () => void; onCancel: () => void;
}) {
  return (
    <div className="small" data-subhook={box}>
      {old && <p className="warn-text">{OLD_BRIDGE}</p>}
      {st && (
        <>
          <p>At most {st.maxHand} {cap(st.handModel ?? "opus")} sub agents and {st.maxThink} {cap(st.thinkModel ?? "fable")} sub agent at one time; the Workflow tool is locked.</p>
          <p>Main agent on {(st.mainModels ?? ["fable", "opus"]).map(cap).join(" or ")}; get-data helpers: {(st.helpers ?? []).join(", ") || "none"}.</p>
          <p><span className={st.on ? "pill open" : "pill closed"}>Switch: {st.on ? "on" : "off"} (Settings, Runs)</span></p>
          <p className="muted"><code>{st.file}</code></p>
          {!st.installed && (st.missing ?? []).length > 0 && (
            <p className="muted guide">Missing on {st.missing.length} of 5 events: {st.missing.join(", ")}</p>
          )}
          {(st.other ?? []).length > 0 && <p className="warn-text">Older copy found: the copy replaces it.</p>}
          {st.error && <p className="bad-text">{st.error}</p>}
          {!st.installed && (
            <p className="muted guide">Writes the hook into {box}'s Claude settings file; every other setting stays, the old file is kept beside it.</p>
          )}
          {!st.installed && (
            <p>
              {!ask ? (
                <button className="chip" data-subhook-copy disabled={busy} onClick={onAsk}>Copy the hook to this box</button>
              ) : (
                <>
                  <button className="chip on" data-subhook-confirm disabled={busy} onClick={onCopy}>Copy now</button>{" "}
                  <button className="chip second" onClick={onCancel}>Cancel</button>
                </>
              )}
            </p>
          )}
        </>
      )}
      {error && !old && <p className="bad-text">{error}</p>}
    </div>
  );
}

export function SubAgentHook({ box }: { box: Box }) {
  const [st, setSt] = useState<HookState | null>(null);
  const [old, setOld] = useState(false);
  const [ask, setAsk] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const send = useCallback(
    (body: object) => {
      setError("");
      setBusy(true);
      return postTo<HookState>(box.url, "/hooks", body).then(
        (s) => { setSt(s); setOld(false); },
        (e) => {
          // a box on older bridge code has no /hooks: it answers 404 {"error":"not found"}
          if ((e as { status?: number }).status === 404) setOld(true);
          else setError(String((e as Error).message ?? e));
        },
      ).finally(() => setBusy(false));
    },
    [box.url],
  );
  useEffect(() => {
    send({ action: "state" });
  }, [send]);
  return (
    <Section id={"subhook-" + box.name} open={false} title={<>Sub agent hook on {box.name}</>}
      extra={<span className={st?.installed && !old ? "pill open" : "pill"}>{hookHeader(st, old, error)}</span>}>
      <HookBody box={box.name} st={st} old={old} error={error} ask={ask} busy={busy}
        onAsk={() => setAsk(true)}
        onCopy={() => { setAsk(false); send({ action: "install", confirm: true }); }}
        onCancel={() => setAsk(false)} />
    </Section>
  );
}
