// The left and right panels: drag to resize, hide and show each (the owner's words, 2026-11-10: "I want the left and
// right panel can resize and hide each of panel"; the pick: "Drag handles and hide buttons"). Remembered in this browser.

// Widths are base px: px at a 16 px root. They are drawn in rem, so a panel grows with the text size (P1, the owner,
// 2026-12-12: "Side panels grow with text"): 320 base px is 20rem, 640 px at the 32 px root.
// leftPinned / rightPinned: the person showed that panel while the window was too narrow for both, so the other one folds.
export type Layout = { left: number; right: number; leftHidden: boolean; rightHidden: boolean; leftPinned?: boolean; rightPinned?: boolean };

export const DEFAULT_LAYOUT: Layout = { left: 320, right: 300, leftHidden: false, rightHidden: false };
export const MIN_PANEL = 180;
const KEY = "aad.layout";

// A panel never gets narrower than MIN_PANEL or wider than 60% of the window, so the middle always keeps room.
// root: the page's root size in px now; the 60% is of the window as drawn, turned into base px.
export const clampWidth = (px: number, windowWidth: number, root = 16) =>
  Math.round(Math.max(MIN_PANEL, Math.min(px, Math.max(MIN_PANEL, (windowWidth * 0.6 * 16) / root))));

export function loadLayout(): Layout {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "{}");
    return { ...DEFAULT_LAYOUT, ...saved };
  } catch {
    return { ...DEFAULT_LAYOUT };
  }
}

export function saveLayout(l: Layout): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(l));
  } catch {
    // private window or blocked storage: the layout still works for this page view
  }
}

// What is drawn for a window (the owner, 2026-12-12: "left and right panel look like shit with the responsive and the
// resize is stuck without any movement, fix them"). The middle keeps MAIN_MIN rem; when the window cannot hold both
// panels at their narrowest and the middle, the right panel folds first, then the left (a pinned panel stays and the
// other folds). Widths stay as the person set them and are cut to what fits, so a drag always moves the edge 1:1
// (before: the drawn width was capped at 35vw while the stored width was not, and the edge did not move).
export const MAIN_MIN = 22; // rem: about 40 characters of the page's text
export const FOLD_AT = 240; // base px (15rem): narrower than this, a panel folds instead of being squeezed
const GUT = 6;
export type Shown = { left: number; right: number; leftHidden: boolean; rightHidden: boolean; folded: ("left" | "right")[] };
// At STACK_AT px and below the page stacks (styles.css @media (max-width: 900px)): one column, no handles and no hide
// buttons, so nothing folds there. Before this, a 390 px phone folded both panels and showed an empty page (2026-12-13).
export const STACK_AT = 900;
export function fit(l: Layout, windowWidth: number, root = 16): Shown {
  if (windowWidth <= STACK_AT) return { left: l.left, right: l.right, leftHidden: l.leftHidden, rightHidden: l.rightHidden, folded: [] };
  const base = (px: number) => (px * 16) / root, px = (b: number) => (b * root) / 16;
  const hidden = { left: l.leftHidden, right: l.rightHidden };
  const folded: ("left" | "right")[] = [];
  const mid = MAIN_MIN * root;
  // a panel is shown only when it gets at least FOLD_AT; a drag may still take it down to MIN_PANEL
  const need = () => (hidden.left ? 0 : px(FOLD_AT) + GUT) + (hidden.right ? 0 : px(FOLD_AT) + GUT) + mid;
  const order: ("left" | "right")[] = l.leftPinned ? ["right", "left"] : l.rightPinned ? ["left", "right"] : ["right", "left"];
  for (const side of order) if (!hidden[side] && need() > windowWidth) (hidden[side] = true, folded.push(side));
  const room = base(windowWidth - mid - (hidden.left ? 0 : GUT) - (hidden.right ? 0 : GUT)); // base px for the panels shown
  let left = l.left, right = l.right;
  if (!hidden.left && !hidden.right && left + right > room) {
    const f = room / (left + right);
    left *= f;
    right *= f;
  } else if (!hidden.left) left = Math.min(left, room);
  else if (!hidden.right) right = Math.min(right, room);
  return { left: Math.round(Math.max(MIN_PANEL, left)), right: Math.round(Math.max(MIN_PANEL, right)), leftHidden: hidden.left, rightHidden: hidden.right, folded };
}
// The widest a panel may be dragged now: the middle keeps MAIN_MIN rem beside the other panel as drawn.
export const maxWidth = (s: Shown, side: "left" | "right", windowWidth: number, root = 16) => {
  const other = side === "left" ? (s.rightHidden ? 0 : (s.right * root) / 16 + GUT) : s.leftHidden ? 0 : (s.left * root) / 16 + GUT;
  return Math.max(MIN_PANEL, Math.floor(((windowWidth - MAIN_MIN * root - other - GUT) * 16) / root));
};

// The grid columns for what is drawn: a hidden panel and its handle take no room; widths in rem grow with the text.
export const gridColumns = (s: Shown) =>
  `${s.leftHidden ? "0 0" : `${w(s.left)} ${GUT}px`} 1fr ${s.rightHidden ? "0 0" : `${GUT}px ${w(s.right)}`}`;
const w = (base: number) => `${base / 16}rem`;
