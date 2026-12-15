// s7, two screens side by side (the owner, 2026-12-14: "I need the personal or agent has a side by side two screens view
// mode, one is the office view, one is the working view to do demo and presentation first, then can do the tracking
// progress later"; pick dec:741: "Split 50/50 + Present mode").
// Split: the Office field on the left, the open tab's body on the right, 50/50, the top kept, the right panel hidden.
// Present: the top hidden too, Office 60% + work 40%; Escape goes back to Split.
// The mode is kept in this browser (localStorage "aad.split"), like the folded top and the panels.
import { keyName } from "./keyMap";
import { useEffect, useRef, useState, type ReactNode } from "react";
import type { TabId } from "./prefs";
import "./split.css";

export type SplitMode = "off" | "split" | "present";
export const SPLIT_KEY = "aad.split";
const MODES: SplitMode[] = ["off", "split", "present"];

export const readMode = (v: string | null): SplitMode => (MODES.includes(v as SplitMode) ? (v as SplitMode) : "off");

/** The Split chip and the "Split: Office + work" row: Split on, or off from Split and Present alike. */
export const toggleSplit = (m: SplitMode): SplitMode => (m === "off" ? "split" : "off");
/** The "Present" row: Present on, or back to Split. */
export const togglePresent = (m: SplitMode): SplitMode => (m === "present" ? "split" : "present");
/** Escape: Present goes back to Split; Split and off stay. */
export const escapeMode = (m: SplitMode): SplitMode => (m === "present" ? "split" : m);

/** The tab the work pane shows: the open tab, or, when the open tab is Office (the left pane has it already), the last
 *  tab opened that is not Office (Inbox when there is none yet). */
export const workTab = (open: TabId, lastWork: TabId | undefined): TabId => (open === "office" ? (lastWork ?? "inbox") : open);

/** The mode, kept in this browser, and the tab the body shows for the open tab. */
export function useSplit(open: TabId): { mode: SplitMode; setMode: (m: SplitMode) => void; tab: TabId } {
  const [mode, setMode] = useState<SplitMode>(() => {
    try { return readMode(localStorage.getItem(SPLIT_KEY)); } catch { return "off"; }
  });
  useEffect(() => {
    try { localStorage.setItem(SPLIT_KEY, mode); } catch { /* blocked storage: this page view only */ }
  }, [mode]);
  const last = useRef<TabId | undefined>(open === "office" ? undefined : open);
  if (open !== "office") last.current = open;
  // Escape leaves Present, unless a popup or a dialog took the key first (they mark it handled)
  useEffect(() => {
    if (mode !== "present") return;
    const key = (e: KeyboardEvent) => { if (e.key === "Escape" && !e.defaultPrevented) { e.preventDefault(); setMode(escapeMode); } };
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  }, [mode]);
  return { mode, setMode, tab: mode === "off" ? open : workTab(open, last.current) };
}

/** The class the app gets: "split" or "present" lay the grid out as two panes (styles.css). */
export const splitClass = (m: SplitMode) => (m === "off" ? "" : m === "split" ? " split" : " split present");

/** The left pane: the Office field, live as the Office tab shows it. Present adds a way out for a mouse. */
export function SplitOffice({ mode, onMode, children }: { mode: SplitMode; onMode: (m: SplitMode) => void; children: ReactNode }) {
  if (mode === "off") return null;
  return (
    <section className="split-office" aria-label="Office" data-split={mode}>
      {mode === "present" && (
        <button className="chip split-leave" title="Back to Split (Escape)" onClick={() => onMode("split")}>Leave Present (Esc)</button>
      )}
      {children}
    </section>
  );
}

/** The header chip; it works the same in the Personal and the Agent governor view. */
export function SplitChip({ mode, onMode }: { mode: SplitMode; onMode: (m: SplitMode) => void }) {
  return (
    <button className={mode === "off" ? "chip split-chip" : "chip split-chip on"} aria-pressed={mode !== "off"}
      title={mode === "off" ? `Office on the left, this tab on the right (also ${keyName("search")}, then type split)` : "Back to one screen"}
      onClick={() => onMode(toggleSplit(mode))}>
      <span aria-hidden="true">◫ </span>Split: Office + work
    </button>
  );
}
