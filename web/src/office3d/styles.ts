// The house style of each project and the town's time of day, shared by the town (town.ts) and the building view
// (OfficeHouse.tsx), so a house looks the same from the street and up close, at the same hour.
// The owner, 2026-12-16: "give me multiple house style" and "at least day noon and night"; 2026-12-16: "I expected each
// kind of building will have one floors art style to zoom in".

/** The house style of each project (our own designs, picked from what each project is). */
export const STYLE: Record<string, string> = { kai: "core", core: "core", "hayaku-desktop-avatar": "hayaku", choinao: "choinao", "ph-th-tactics": "phetho",
  "o-n-t-u-train-story": "doantau", toangtown: "toangtown", "falling-block-puzzle": "falling", "kpi-pwa": "kpi", ivss: "ivss" };
/** A project with no house of its own yet gets one of the 4 first houses, the same one in the town and up close. */
export const styleOf = (id: string, i: number) => STYLE[id] ?? ["core", "kpi", "falling", "hayaku"][i % 4];

export type Tod = "noon" | "night";
const TOD_KEY = "aad.office.tod";
const subs = new Set<(t: Tod) => void>();
/** Noon or night: what the owner last picked in this tab, else by the clock (6 to 18 is noon). */
export function todNow(): Tod {
  try { const v = sessionStorage.getItem(TOD_KEY); if (v === "noon" || v === "night") return v; } catch { /* no storage */ }
  const h = new Date().getHours(); return h >= 6 && h < 18 ? "noon" : "night";
}
export function setTod(t: Tod) { try { sessionStorage.setItem(TOD_KEY, t); } catch { /* no storage */ } subs.forEach((f) => f(t)); }
export function onTod(f: (t: Tod) => void) { subs.add(f); return () => { subs.delete(f); }; }

/** Clear, rain or snow: shared by the town and the house fronts over it (the owner, 2026-12-18: "the floor list need to
 * match the 3D style of the town with the environment and the effect on"), kept for this tab. */
export type Wx = "clear" | "rain" | "snow";
const WX_KEY = "aad.office.wx";
const wsubs = new Set<(w: Wx) => void>();
export function wxNow(): Wx { try { const v = sessionStorage.getItem(WX_KEY); if (v === "rain" || v === "snow") return v; } catch { /* no storage */ } return "clear"; }
export function setWx(w: Wx) { try { sessionStorage.setItem(WX_KEY, w); } catch { /* no storage */ } wsubs.forEach((f) => f(w)); }
export function onWx(f: (w: Wx) => void) { wsubs.add(f); return () => { wsubs.delete(f); }; }
