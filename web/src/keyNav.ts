import type { FocusEvent } from "react";

// s11 (the owner, 2026-12-14): "the left panel can access via keyboard only: use Ctrl + Space to open the popup search
// tab and search action, then when choose tab then the search popup is closed and the popup to choose item inside tabs
// is opened to choose which item will comes in, then use Ctrl + Backspace to open the choose item popup again to
// transverse between items". Picks: "Outside text boxes" (Ctrl + Backspace keeps its word delete inside a text box),
// "Phone as now" (900 px and narrower keep the panel), "Ctrl + Space only" (Ctrl + K is gone).
type Key = { key: string; code?: string; ctrlKey: boolean; metaKey: boolean; altKey: boolean; shiftKey?: boolean; target?: EventTarget | null };

// Ctrl + Space (Cmd + Space is the Mac's own search, so only Ctrl): the search popup of tabs and actions
const isSpace = (e: Key) => e.code === "Space" || e.key === " ";
export const isSearchKey = (e: Key) => e.ctrlKey && !e.altKey && !e.metaKey && !e.shiftKey && isSpace(e);

// s6 (the owner, dec:738): Ctrl + Shift + Space switches between Personal and Agent governor, anywhere (as Ctrl + Space:
// inside a text box too)
export const isViewKey = (e: Key) => e.ctrlKey && !!e.shiftKey && !e.altKey && !e.metaKey && isSpace(e);

// a place where Ctrl + Backspace deletes a word: a text box, a text area, a select or editable text
export function isTextBox(t: EventTarget | null | undefined): boolean {
  const el = t as HTMLElement | null;
  if (!el || !el.tagName) return false;
  if (el.isContentEditable) return true;
  if (el.tagName === "TEXTAREA" || el.tagName === "SELECT") return true;
  if (el.tagName !== "INPUT") return false;
  const type = ((el as HTMLInputElement).type || "text").toLowerCase();
  return !["button", "checkbox", "radio", "range", "color", "file", "submit", "reset", "image"].includes(type);
}

// Ctrl + Backspace outside a text box: the item popup of the tab shown, again
export const isItemKey = (e: Key) => e.ctrlKey && !e.altKey && !e.metaKey && e.key === "Backspace" && !isTextBox(e.target);

// the rows of a tab's list that a pick can open ("Show more" and empty-list lines are muted, never picked)
export const ROW = ".row:not(.muted)";

// rows whose words hold every word typed, in any order
export function matches(text: string, q: string): boolean {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const t = text.toLowerCase();
  return words.every((w) => t.includes(w));
}

// the next row index after an arrow, around the ends
export const nextAt = (at: number, n: number, by: 1 | -1) => (n ? (at + by + n) % n : 0);

// The owner (2026-12-14): "I want the Ctrl + Up is to scroll up by 1 screen and Ctrl + Down is scroll down by one
// screen". -1 up, 1 down, 0 not this key. Pick "One-line boxes scroll" (2026-12-14): a one-line box (the popup search
// box too) scrolls; a text area or editable text keeps Ctrl + Up and Down for moving the cursor by a paragraph.
export const multiLine = (t: EventTarget | null | undefined) => isTextBox(t) && (t as HTMLElement).tagName !== "INPUT";
export const pageKey = (e: Key): -1 | 0 | 1 =>
  !e.ctrlKey || e.altKey || e.metaKey || e.shiftKey || multiLine(e.target) ? 0 : e.key === "ArrowUp" ? -1 : e.key === "ArrowDown" ? 1 : 0;

// what one screen scrolls: an open popup first (the menu scrolls its rows only, P21b), else the body when it scrolls itself (wide screens), else the page
export function screenBox(doc: Document): HTMLElement {
  const open = [...doc.querySelectorAll<HTMLElement>(".tab-menu-list.key-pop [role=listbox], aside.items-pop")].find((e) => e.checkVisibility?.());
  if (open) return open;
  const main = doc.querySelector<HTMLElement>("main.main");
  if (main && main.scrollHeight > main.clientHeight + 1 && getComputedStyle(main).overflowY !== "visible") return main;
  return (doc.scrollingElement as HTMLElement) ?? doc.documentElement;
}

// The owner (2026-12-14): "I want Alt when inside a text box means out focus of the textbox". A lone Alt: pressed and let
// go with no other key between (Alt + a key stays that key's shortcut; AltGr is Ctrl + Alt and never counts).
export function loneAlt() {
  let armed = false;
  return {
    down(e: Key) { armed = e.key === "Alt" && !e.ctrlKey && !e.metaKey && !e.shiftKey; },
    up(e: Key): boolean { const hit = armed && e.key === "Alt" && isTextBox(e.target); armed = false; return hit; },
  };
}

// the owner, 2026-12-14: "when out of focus of the popup ... correct behavior should be close the popup when out of
// focus": focus that leaves a popup for another place on the page closes it. A switch to another window keeps it
// open (the page itself lost focus; the browser puts focus back in the popup on return).
export function closeOnLeave(close: () => void) {
  return (e: FocusEvent<HTMLElement>) => {
    const box = e.currentTarget;
    setTimeout(() => { if (box.isConnected && document.hasFocus() && !box.contains(document.activeElement)) close(); }, 0);
  };
}

// The owner (2026-12-14): "I also want to have the hotkey for Home and End to move the text cursor as some keyboard don't
// have it, maybe can take from vim to push the hotkey to its limit"; pick "Vim symbols with Alt": Alt + 6 (^) line start,
// Alt + 4 ($) line end, Alt + G (gg) top of the box, Alt + Shift + G (G) end of the box. Shift with 6 or 4 selects while
// moving, as Shift + Home and Shift + End. Inside a text box only; the digit is read from its key place (code), so
// Shift + 6 (^) and Shift + 4 ($) count on any layout. AltGr (Ctrl + Alt) never counts.
export type CursorTo = "lineStart" | "lineEnd" | "boxStart" | "boxEnd";
export function cursorKey(e: Key): { to: CursorTo; select: boolean } | null {
  if (!e.altKey || e.ctrlKey || e.metaKey || !isTextBox(e.target) || (e.target as HTMLElement).tagName === "SELECT") return null;
  const shift = !!e.shiftKey;
  if (e.code === "Digit6") return { to: "lineStart", select: shift };
  if (e.code === "Digit4") return { to: "lineEnd", select: shift };
  if (e.code === "KeyG") return { to: shift ? "boxEnd" : "boxStart", select: false };
  return null;
}

// where the cursor lands in a text: lines are split by line breaks (a long line wrapped on screen is one line)
export function cursorAt(text: string, at: number, to: CursorTo): number {
  if (to === "boxStart") return 0;
  if (to === "boxEnd") return text.length;
  if (to === "lineStart") return text.lastIndexOf("\n", at - 1) + 1;
  const end = text.indexOf("\n", at);
  return end < 0 ? text.length : end;
}

// moves the cursor in a text box or text area (select: the far end of the selection moves, the near end stays)
export function moveCursor(box: HTMLInputElement | HTMLTextAreaElement, to: CursorTo, select: boolean) {
  const back = box.selectionDirection === "backward";
  const from = select ? (back ? box.selectionEnd : box.selectionStart) ?? 0 : 0;
  const moving = (back ? box.selectionStart : box.selectionEnd) ?? 0;
  const at = cursorAt(box.value, moving, to);
  if (!select) box.setSelectionRange(at, at);
  else box.setSelectionRange(Math.min(from, at), Math.max(from, at), at < from ? "backward" : "forward");
}

// s8 (the owner, 2026-12-14): "I'll need hotkey Tab to transverse through sections with smoother and lesser steps
// action"; "when hold tab I want all section folded, then with this the normal tab will move inside the section"
// (dec:741). Picks (dec:742): after a number "Stay folded"; plain Tab on the last control of the open section goes
// "Back to its first control". The hook is TabHold.tsx; these are its pure parts.
export const FOLD_EVENT = "aad-fold"; // sent to a <section>: it folds (Section.tsx)
export const OPEN_EVENT = "aad-open"; // sent to a <section>: it opens
export const HOLD_MS = 300; // a Tab held this long is a hold; a quicker tap is a plain Tab

// Tab or Shift + Tab, with no Ctrl, Alt or Cmd (those stay the browser's and the system's)
export const isPlainTab = (e: Key) => e.key === "Tab" && !e.ctrlKey && !e.altKey && !e.metaKey;

// hold or tap. down: "tap" the first press (it moves as a plain Tab), "wait" a key repeat before the hold time,
// "hold" the press just became a hold, "held" a repeat after it. tick: the hold timer fired (true: it is a hold now).
// up: the key went up, "hold" when it was held. Times are ms, given by the caller, so tests need no clock.
type TabKey = Key & { repeat?: boolean };
export function tabHolder(ms = HOLD_MS) {
  let at: number | null = null, held = false;
  return {
    down(e: TabKey, t: number): "tap" | "wait" | "hold" | "held" | null {
      if (!isPlainTab(e)) return null;
      if (at === null || !e.repeat) { at = t; held = false; return "tap"; }
      if (held) return "held";
      if (t - at >= ms) { held = true; return "hold"; }
      return "wait";
    },
    tick(t: number): boolean {
      if (at === null || held || t - at < ms) return false;
      held = true;
      return true;
    },
    up(e: Key): "tap" | "hold" | null {
      if (e.key !== "Tab" || at === null) return null;
      const was = held;
      at = null; held = false;
      return was ? "hold" : "tap";
    },
    reset() { at = null; held = false; },
  };
}

// the number badges, one page of 9 at a time. Q8 (the owner, 2026-12-15, pick "A: popup, one key each": "do 1 to 9 as
// one page, transverse through page with left + right arrow"): page 0 holds sections 1 to 9 in page order, page 1 the
// next 9, each numbered 1 to 9 again
export const PAGE = 9;
export const pages = (n: number) => Math.max(1, Math.ceil(n / PAGE));
export const badges = <T>(secs: T[], page = 0): [T, number][] => secs.slice(page * PAGE, page * PAGE + PAGE).map((s, i) => [s, i + 1]);
// Right goes to the next page and Left to the one before; past the last page it goes round to the first, and back
export const pageStep = (page: number, n: number, by: 1 | -1) => nextAt(page, pages(n), by);
// the arrow pressed while the popup shows: Right 1, Left -1, else 0 (no Ctrl, Alt or Cmd)
export const arrowPage = (e: Key): -1 | 0 | 1 =>
  e.ctrlKey || e.altKey || e.metaKey ? 0 : e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;

// the number pressed while the badges show: 1 to 9 on the top row or the number pad, no Ctrl, Alt or Cmd; else 0
export function numberKey(e: Key): number {
  if (e.ctrlKey || e.altKey || e.metaKey) return 0;
  const m = /^(?:Digit|Numpad)([1-9])$/.exec(e.code ?? "");
  return m ? Number(m[1]) : 0;
}

// the next control inside the open section: Tab after the last goes back to the first, Shift + Tab before the first
// goes to the last; at -1 (the focus is not on one of them) Tab goes to the first and Shift + Tab to the last
export function loopAt(at: number, n: number, back: boolean): number {
  if (n <= 0) return -1;
  if (at < 0 || at >= n) return back ? n - 1 : 0;
  return back ? (at - 1 + n) % n : (at + 1) % n;
}
