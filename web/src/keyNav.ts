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
