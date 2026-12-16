// The orders and the run tracks the bridge writes (orders.py, track.py): who decided what and when, and what a going run
// does now. Kept from the Office field (2026-12-08: "Pick the orders log (A) and build it with the two levels"); the pixel
// field that drew them is gone (plan 0fc31c73: "I don't want pixel anymore").
// bridge track.py: what a going run does now, from its own tool calls
export type TrackLine = { text: string; kind: string; at: string };
export type Track = { id: string; planId: string; stepId: string; sessionId: string; machine: string; n: number; files: number; text: string; kind: string; at: string; last: TrackLine[] };
// bridge orders.py: one line per decision
// bridge orders.py v2 (the owner, 2026-12-09): hlc = the hybrid logical clock "<ms>.<counter>.<machine>"; rebuilt = made from
// older records ("Rebuild from records, marked")
export type Order = { id: string; at: string; hlc?: string; rebuilt?: boolean; level: "room" | "field"; who: string; what: string; why: string; planId: string; stepId: string; sessionId: string; runId: string; machine: string };

/** The sort key of an order: its hlc; an older line with none sorts by its wall time, the same way the bridge does. */
export const stampOf = (o: Pick<Order, "hlc" | "at" | "machine">) =>
  o.hlc || `${String(Math.max(0, Date.parse(o.at) || 0)).padStart(13, "0")}.0000.${o.machine ?? ""}`;
/** Newest first by the clock, not by each box's wall time: close events from two boxes keep their cause order. */
export const byClock = <T extends Pick<Order, "hlc" | "at" | "machine">>(rows: T[] | null): T[] | null =>
  rows && [...rows].sort((a, b) => stampOf(b).localeCompare(stampOf(a)));

// P12 (the owner, 2026-12-13: "B: whole in list, action on desk"): a desk label shows the action alone, so it stays short
// with no cut; the whole text is in the Live track and the worker's card (Worker.text)
