// s7, two screens side by side (the owner, 2026-12-14: "I need the personal or agent has a side by side two screens view
// mode, one is the office view, one is the working view to do demo and presentation first, then can do the tracking
// progress later"; pick dec:741: "Split 50/50 + Present mode").
// Split: the Office field on the left, the open tab's body on the right, 50/50, the top kept, the right panel hidden.
// Present: the top hidden too, Office 60% + work 40%; Escape goes back to Split.
// Full (the owner, 2026-12-15: "add the office fullscreen"): the Office field alone on the whole screen, the browser in
// fullscreen too; Escape or the corner button goes back to the mode it came from.
// The mode is kept in this browser (localStorage "aad.split"), like the folded top and the panels; Full is not kept,
// since a browser opens fullscreen only on a click or a key.
import { keyName } from "./keyMap";
import { useEffect, useRef, useState, type ReactNode } from "react";
import type { TabId } from "./prefs";
import "./split.css";

export type SplitMode = "off" | "split" | "present" | "full";
export const SPLIT_KEY = "aad.split";
const KEPT: SplitMode[] = ["off", "split", "present"];

export const readMode = (v: string | null): SplitMode => (KEPT.includes(v as SplitMode) ? (v as SplitMode) : "off");

/** The Split chip and the "Split: Office + work" row: Split on, or off from Split, Present and Full alike. */
export const toggleSplit = (m: SplitMode): SplitMode => (m === "off" ? "split" : "off");
/** The "Present" row: Present on, or back to Split. */
export const togglePresent = (m: SplitMode): SplitMode => (m === "present" ? "split" : "present");
/** Escape: Present goes back to Split; Full goes back to the mode it came from; Split and off stay. */
export const escapeMode = (m: SplitMode, before: SplitMode = "off"): SplitMode =>
  m === "present" ? "split" : m === "full" ? (before === "full" ? "off" : before) : m;
/** The mode kept in this browser: Full keeps the mode it came from. */
export const keptMode = (m: SplitMode, before: SplitMode): SplitMode => (m === "full" ? (before === "full" ? "off" : before) : m);

/** The tab the work pane shows: the open tab, or, when the open tab is Office (the left pane has it already), the last
 *  tab opened that is not Office (Inbox when there is none yet). */
export const workTab = (open: TabId, lastWork: TabId | undefined): TabId => (open === "office" ? (lastWork ?? "inbox") : open);

const enterBrowserFull = () => {
  try { if (!document.fullscreenElement) void document.documentElement.requestFullscreen?.().catch(() => undefined); } catch { /* no fullscreen: the page alone fills the window */ }
};
const leaveBrowserFull = () => {
  try { if (document.fullscreenElement) void document.exitFullscreen?.().catch(() => undefined); } catch { /* already out */ }
};

/** The mode, kept in this browser, and the tab the body shows for the open tab. */
export function useSplit(open: TabId): { mode: SplitMode; setMode: (m: SplitMode) => void; tab: TabId; toggleFull: () => void } {
  const [mode, setRaw] = useState<SplitMode>(() => {
    try { return readMode(localStorage.getItem(SPLIT_KEY)); } catch { return "off"; }
  });
  const before = useRef<SplitMode>(mode === "full" ? "off" : mode);
  // the browser fullscreen starts inside the click or key itself (browsers allow it only there)
  const setMode = (m: SplitMode) => {
    if (m === "full" && mode !== "full") { before.current = mode; enterBrowserFull(); }
    if (m !== "full" && mode === "full") leaveBrowserFull();
    setRaw(m);
  };
  const toggleFull = () => setMode(mode === "full" ? escapeMode("full", before.current) : "full");
  useEffect(() => {
    try { localStorage.setItem(SPLIT_KEY, keptMode(mode, before.current)); } catch { /* blocked storage: this page view only */ }
  }, [mode]);
  const last = useRef<TabId | undefined>(open === "office" ? undefined : open);
  if (open !== "office") last.current = open;
  // Escape leaves Present and Full, unless a popup or a dialog took the key first (they mark it handled)
  useEffect(() => {
    if (mode !== "present" && mode !== "full") return;
    const key = (e: KeyboardEvent) => { if (e.key === "Escape" && !e.defaultPrevented) { e.preventDefault(); setMode(escapeMode(mode, before.current)); } };
    document.addEventListener("keydown", key);
    // in browser fullscreen the browser takes Escape itself and only ends the fullscreen: Full ends with it
    const gone = () => { if (mode === "full" && !document.fullscreenElement) setMode(escapeMode("full", before.current)); };
    document.addEventListener("fullscreenchange", gone);
    return () => { document.removeEventListener("keydown", key); document.removeEventListener("fullscreenchange", gone); };
  }, [mode]);
  return { mode, setMode, tab: mode === "off" ? open : workTab(open, last.current), toggleFull };
}

/** The class the app gets: "split", "present" or "full" lay the grid out (split.css). */
export const splitClass = (m: SplitMode) => (m === "off" ? "" : m === "split" ? " split" : m === "present" ? " split present" : " split full");

/** The left pane: the Office field, live as the Office tab shows it. Present and Full add a way out for a mouse. */
export function SplitOffice({ mode, onMode, onFull, children }: { mode: SplitMode; onMode: (m: SplitMode) => void; onFull: () => void; children: ReactNode }) {
  if (mode === "off") return null;
  return (
    <section className="split-office" aria-label="Office" data-split={mode}>
      {mode === "present" && (
        <button className="chip split-leave" title="Back to Split (Escape)" onClick={() => onMode("split")}>Leave Present (Esc)</button>
      )}
      {mode === "full" ? (
        <button className="chip split-leave" title="Back to the screen before (Escape)" onClick={onFull}>Leave fullscreen (Esc)</button>
      ) : (
        <button className="chip split-leave" title="The Office alone on the whole screen (Escape leaves)" onClick={onFull}><span aria-hidden="true">⛶ </span>Fullscreen</button>
      )}
      {children}
    </section>
  );
}

/** The header chips; they work the same in the Personal and the Agent governor view. */
export function SplitChip({ mode, onMode, onFull }: { mode: SplitMode; onMode: (m: SplitMode) => void; onFull: () => void }) {
  return (
    <>
      <button className={mode === "off" ? "chip split-chip" : "chip split-chip on"} aria-pressed={mode !== "off"}
        title={mode === "off" ? `Office on the left, this tab on the right (also ${keyName("search")}, then type split)` : "Back to one screen"}
        onClick={() => onMode(toggleSplit(mode))}>
        <span aria-hidden="true">◫ </span>Split: Office + work
      </button>
      <button className="chip split-chip" title={`The Office alone on the whole screen; Escape leaves (also ${keyName("search")}, then type fullscreen)`}
        onClick={onFull}>
        <span aria-hidden="true">⛶ </span>Office fullscreen
      </button>
    </>
  );
}
