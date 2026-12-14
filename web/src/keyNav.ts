import type { FocusEvent } from "react";

// s11 (the owner, 2026-12-14): "the left panel can access via keyboard only: use Ctrl + Space to open the popup search
// tab and search action, then when choose tab then the search popup is closed and the popup to choose item inside tabs
// is opened to choose which item will comes in, then use Ctrl + Backspace to open the choose item popup again to
// transverse between items". Picks: "Outside text boxes" (Ctrl + Backspace keeps its word delete inside a text box),
// "Phone as now" (900 px and narrower keep the panel), "Ctrl + Space only" (Ctrl + K is gone).
type Key = { key: string; code?: string; ctrlKey: boolean; metaKey: boolean; altKey: boolean; shiftKey?: boolean; target?: EventTarget | null };

// Ctrl + Space (Cmd + Space is the Mac's own search, so only Ctrl): the search popup of tabs and actions
export const isSearchKey = (e: Key) => e.ctrlKey && !e.altKey && !e.metaKey && (e.code === "Space" || e.key === " ");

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
// screen". -1 up, 1 down, 0 not this key. Outside text boxes, as Ctrl + Backspace ("Outside text boxes"): in a text box
// Ctrl + Up and Down keep moving the cursor by a paragraph.
export const pageKey = (e: Key): -1 | 0 | 1 =>
  !e.ctrlKey || e.altKey || e.metaKey || e.shiftKey || isTextBox(e.target) ? 0 : e.key === "ArrowUp" ? -1 : e.key === "ArrowDown" ? 1 : 0;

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
