// The house style of each project and the town's time of day, shared by the 3D town (town3d.ts) and the views over it,
// so a house looks the same from the street and up close, at the same hour.
// The owner, 2026-12-16: "give me multiple house style" and "at least day noon and night"; 2026-12-16: "I expected each
// kind of building will have one floors art style to zoom in".

/** The house style of each project (our own designs, picked from what each project is). */
export const STYLE: Record<string, string> = { kai: "core", core: "core", "hayaku-desktop-avatar": "hayaku", choinao: "choinao", "ph-th-tactics": "phetho",
  "o-n-t-u-train-story": "doantau", toangtown: "toangtown", "falling-block-puzzle": "falling", "kpi-pwa": "kpi", ivss: "ivss" };
/** A project with no house of its own yet gets one of the 4 first houses, the same one in the town and up close. */
export const styleOf = (id: string, i: number) => STYLE[id] ?? ["core", "kpi", "falling", "hayaku"][i % 4];

export type Tod = "noon" | "night";
export type Wx = "clear" | "rain" | "snow";
// Auto time and weather (the owner, 2026-12-27: "check for the weather and time auto regconize and auto change, still keep
// the manual to override it"; picks "B. The browser's location" and "A. Until you press Auto"):
// - time on Auto follows the sun of the device's place (Open-Meteo sunrise and sunset), else the clock (6 to 18 is noon);
//   it is checked each minute, so a page left open turns to night by itself
// - weather on Auto is the real weather now at the device's place (Open-Meteo, free, no key; the place is rounded to
//   about 1 km and sent every 30 min); the browser asks once per device for the place; refused, the weather stays Clear
// - a hand pick (≡ menu, T, W) holds in this browser until Auto is pressed again (localStorage)
// sessionStorage aad.office.tod / aad.office.wx still force a value for this tab (the Office checks set them)
const TOD_KEY = "aad.office.tod", WX_KEY = "aad.office.wx", PICK_TOD = "aad.office.todpick", PICK_WX = "aad.office.wxpick", SKY_KEY = "aad.office.sky";
const subs = new Set<(t: Tod) => void>(), wsubs = new Set<(w: Wx) => void>(), msubs = new Set<() => void>();
const ss = (k: string) => { try { return sessionStorage.getItem(k); } catch { return null; } };
const ls = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
const lset = (k: string, v: string | null) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch { /* no storage */ } };
/** what Open-Meteo last said for this device (kept 30 min): weather code, sunrise and sunset (unix seconds), when read */
type Sky = { code: number; rise: number; set: number; at: number };
let sky: Sky | null = (() => { try { const v = JSON.parse(ls(SKY_KEY) || "null"); return v && typeof v.at === "number" ? v : null; } catch { return null; } })();
/** "ok" the place is known, "ask" not asked yet, "no" refused or not there, "err" the weather service did not answer */
let place: "ok" | "ask" | "no" | "err" = "ask";
const wxOfCode = (c: number): Wx => ((c >= 71 && c <= 77) || c === 85 || c === 86 ? "snow" : (c >= 51 && c <= 67) || (c >= 80 && c <= 82) || c >= 95 ? "rain" : "clear");
function autoTod(): Tod {
  const now = Date.now() / 1000;
  if (sky && sky.rise && sky.set && now - sky.at < 36 * 3600) { const d = Math.floor((now - sky.rise) / 86400) * 86400; return now >= sky.rise + d && now < sky.set + d ? "noon" : "night"; }
  const h = new Date().getHours(); return h >= 6 && h < 18 ? "noon" : "night";
}
const autoWx = (): Wx => (sky && Date.now() / 1000 - sky.at < 3 * 3600 ? wxOfCode(sky.code) : "clear");
/** "auto" or the hand pick */
export const todMode = (): "auto" | Tod => { const v = ls(PICK_TOD); return v === "noon" || v === "night" ? v : "auto"; };
export const wxMode = (): "auto" | Wx => { const v = ls(PICK_WX); return v === "clear" || v === "rain" || v === "snow" ? v : "auto"; };
/** Noon or night now: a tab's forced value, else the hand pick, else Auto */
export function todNow(): Tod { const f = ss(TOD_KEY); if (f === "noon" || f === "night") return f; const m = todMode(); return m === "auto" ? autoTod() : m; }
/** Clear, rain or snow now (the owner, 2026-12-18: "the floor list need to match the 3D style of the town with the environment and the effect on") */
export function wxNow(): Wx { const f = ss(WX_KEY); if (f === "clear" || f === "rain" || f === "snow") return f; const m = wxMode(); return m === "auto" ? autoWx() : m; }
/** what Auto weather knows: the place state, for the menu's Auto button */
export const skyPlace = () => place;
let lastT = "", lastW = "";
/** html[data-ow-light]: the page is in its light theme, where the panels stay cream at night too (office-warm.css) */
let osDark: MediaQueryList | null = null;
function tellLight() { const h = document.documentElement, t = h.dataset.theme; h.toggleAttribute("data-ow-light", t === "light" || (t !== "dark" && !osDark?.matches)); }
/** once for the page's life: the Settings tab and the computer can both change the theme while the Office is open */
function watchTheme() {
  if (osDark) return;
  osDark = window.matchMedia("(prefers-color-scheme: dark)"); osDark.addEventListener("change", tellLight);
  new MutationObserver(tellLight).observe(document.documentElement, { attributeFilter: ["data-theme"] }); tellLight();
}
function tell() { const t = todNow(), w = wxNow(); document.documentElement.dataset.owSky = t + "-" + w;
  if (t !== lastT) { lastT = t; subs.forEach((f) => f(t)); } if (w !== lastW) { lastW = w; wsubs.forEach((f) => f(w)); } msubs.forEach((f) => f()); }
/** a hand pick: holds until Auto; "auto" goes back to the clock and the real weather */
export function setTod(t: Tod | "auto") { try { sessionStorage.removeItem(TOD_KEY); } catch { /* no storage */ } lset(PICK_TOD, t === "auto" ? null : t); tell(); }
export function setWx(w: Wx | "auto") { try { sessionStorage.removeItem(WX_KEY); } catch { /* no storage */ } lset(PICK_WX, w === "auto" ? null : w); if (w === "auto") void readSky(true); tell(); }
export function onTod(f: (t: Tod) => void) { subs.add(f); return () => { subs.delete(f); }; }
export function onWx(f: (w: Wx) => void) { wsubs.add(f); return () => { wsubs.delete(f); }; }
/** any change of mode, value or place state (the menu redraws its Auto buttons) */
export function onSky(f: () => void) { msubs.add(f); return () => { msubs.delete(f); }; }
let reading: Promise<void> | null = null;
/** the device's place, then Open-Meteo's weather now and today's sun times there; at most once in 30 min */
function readSky(force = false): Promise<void> {
  if (reading) return reading;
  if (!force && sky && Date.now() / 1000 - sky.at < 1800) { place = "ok"; return Promise.resolve(); }
  if (typeof navigator === "undefined" || !navigator.geolocation) { place = "no"; tell(); return Promise.resolve(); }
  reading = new Promise<GeolocationPosition | null>((ok) => navigator.geolocation.getCurrentPosition(ok, () => ok(null), { maximumAge: 3600_000, timeout: 20_000 }))
    .then(async (pos) => {
      if (!pos) { place = "no"; return; }
      const la = pos.coords.latitude.toFixed(2), lo = pos.coords.longitude.toFixed(2);
      const r = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${la}&longitude=${lo}&current=weather_code&daily=sunrise,sunset&timeformat=unixtime&timezone=auto&forecast_days=1`);
      if (!r.ok) { place = "err"; return; }
      const j = await r.json() as { current?: { weather_code?: number }; daily?: { sunrise?: number[]; sunset?: number[] } };
      sky = { code: j.current?.weather_code ?? 0, rise: j.daily?.sunrise?.[0] ?? 0, set: j.daily?.sunset?.[0] ?? 0, at: Date.now() / 1000 }; place = "ok";
      lset(SKY_KEY, JSON.stringify(sky));
    })
    .catch(() => { place = "err"; })
    .finally(() => { reading = null; tell(); });
  return reading;
}
let timer = 0, users = 0;
/** the Office starts the sky while it is open: the clock each minute, the weather each 30 min (only while one is on Auto) */
export function startSky() {
  users++; watchTheme();
  if (!timer) { const tick = () => { if (wxMode() === "auto" || todMode() === "auto") void readSky(); tell(); };
    tick(); timer = window.setInterval(tick, 60_000); }
  return () => { users--; if (!users && timer) { clearInterval(timer); timer = 0; } };
}
