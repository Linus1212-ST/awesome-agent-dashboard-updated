// The Office tab: it opens on Now, the field of every plan's room (the owner, 2026-12-08: "Now first"; "each plan is a
// small room inside the big field"); the replays of one plan are one press away (OfficeView.tsx).
import { useEffect, useRef, useState } from "react";
import type { Plan } from "./data";
import { OfficeField } from "./OfficeField";
import { OfficeView } from "./OfficeView";

// nowOnly: the Split pane (the owner, 2026-12-15, Q1 "drop the Now/Replays buttons and stats so the Office field starts at
// the top, like the mockup?": "yes"): the field alone, no Now/Replays buttons, and a plan picked in the work pane never
// turns it into replays (there is no button left to come back)
export function OfficeTab({ plans, plan, onOpenItem, onPickPlan, bridges, nowOnly = false }: { plans: Plan[]; plan?: Plan; onOpenItem?: (id: string) => void; onPickPlan?: (id: string) => void; bridges?: Parameters<typeof OfficeField>[0]["bridges"]; nowOnly?: boolean }) {
  const [mode, setMode] = useState<"now" | "replay">("now");
  // a plan picked in the list on the left opens its replays; the plan the tab came up with does not
  const first = useRef(plan?.id);
  useEffect(() => {
    if (first.current === undefined) first.current = plan?.id;
    else if (plan?.id !== first.current) { first.current = plan?.id; setMode("replay"); }
  }, [plan?.id]);
  if (nowOnly) return <OfficeField plans={plans} bridges={bridges} onOpenItem={onOpenItem} />;
  return (
    <>
      <div className="of-acts of-mode" data-office-mode={mode}>
        <button className={mode === "now" ? "of-opt on" : "of-opt"} onClick={() => setMode("now")}>Now: the field</button>
        <button className={mode === "replay" ? "of-opt on" : "of-opt"} disabled={!plan} onClick={() => setMode("replay")}>Replays: {plan ? plan.title : "pick a plan"}</button>
      </div>
      {mode === "now" || !plan
        ? <OfficeField plans={plans} bridges={bridges} onOpenItem={onOpenItem} onReplay={(id) => { first.current = id; onPickPlan?.(id); setMode("replay"); }} />
        : <OfficeView key={plan.id} plan={plan} onOpenItem={onOpenItem} replay />}
    </>
  );
}
