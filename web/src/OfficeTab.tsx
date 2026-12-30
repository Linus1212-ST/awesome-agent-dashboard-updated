// The Office tab: the 2.5D warm town drawn by our engine (plan 0fc31c73; the owner, 2026-12-16: "I don't want pixel
// anymore, try to do a 2.5D with smooth and vibrant texture"; "ok great, start working on this look and all the building
// and office plan"). Town -> building -> floor (OfficeWarm.tsx). The Split pane shows the same Office.
import type { Plan } from "./data";
import type { Bridges } from "./Health";
import { OfficeWarm, type OfficeStart } from "./OfficeWarm";

export function OfficeTab({ plans, onOpenItem, onOpenSession, full, bridges, onStart }: { plans: Plan[]; plan?: Plan; onOpenItem?: (id: string) => void; onOpenSession?: (id: string) => void; onPickPlan?: (id: string) => void; bridges?: unknown; nowOnly?: boolean; full?: boolean; onStart?: OfficeStart }) {
  return <OfficeWarm plans={plans} onOpenItem={onOpenItem} onOpenSession={onOpenSession} full={full} bridges={bridges as Bridges | undefined} onStart={onStart} />;
}
