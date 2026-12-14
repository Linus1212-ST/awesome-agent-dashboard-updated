import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { FOLD_EVENT, OPEN_EVENT, badges, isPlainTab, loopAt, numberKey, tabHolder, HOLD_MS } from "./keyNav";

// s8 (the owner, 2026-12-14): "I'll need hotkey Tab to transverse through sections with smoother and lesser steps
// action"; "when hold tab I want all section folded, then with this the normal tab will move inside the section"
// (dec:741). Picks (dec:742): after a number "Stay folded"; plain Tab on the last control of the open section goes
// "Back to its first control".
// Hold Tab: every section of the body folds, the top bar is section 1 and the body's sections 2 to 9 in page order,
// each with a number badge. A number opens its section (the others stay folded) and puts the focus on its first
// control; then plain Tab and Shift + Tab go around inside it. Hold Tab again to leave. A quick tap stays a plain Tab.

const CONTROL = 'a[href], button, input:not([type="hidden"]), select, textarea, summary, [contenteditable="true"], [tabindex]';

// the controls a plain Tab reaches inside a place, in page order (the section's own head is left out: it would fold it)
function controls(place: HTMLElement): HTMLElement[] {
  const head = place.querySelector(":scope > .sec-wrap > .sec-head");
  return [...place.querySelectorAll<HTMLElement>(CONTROL)].filter((c) =>
    c !== head && c.tabIndex >= 0 && !(c as HTMLButtonElement).disabled && !c.closest("[inert]") && (c.checkVisibility?.() ?? true));
}

// the numbered places: the top bar, then the body's sections that sit in no other section
function places(): HTMLElement[] {
  const top = document.querySelector<HTMLElement>("header.top");
  const main = document.querySelector<HTMLElement>("main.main");
  const secs = main ? [...main.querySelectorAll<HTMLElement>("section.sec")].filter((s) => !s.parentElement?.closest("section.sec") && (s.checkVisibility?.() ?? true)) : [];
  return top ? [top, ...secs] : secs;
}

// where a badge is drawn: a section's head, or the top bar itself
const badgeOn = (p: HTMLElement) => (p.matches("section.sec") ? p.querySelector<HTMLElement>(":scope > .sec-wrap > .sec-head") : p);

// a popup (the search, the item list, a dialog) keeps Tab for itself
const inPopup = (el: Element | null) => !!el?.closest?.("[role=dialog], .key-pop");

type Mode = { kind: "off" } | { kind: "badges"; count: number } | { kind: "inside"; n: number };

export function TabHold() {
  const [mode, setMode] = useState<Mode>({ kind: "off" });
  const shown = useRef<HTMLElement[]>([]); // the places in badge order, while the badges show
  const scope = useRef<HTMLElement | null>(null); // the open section a plain Tab goes around in
  const kind = useRef<Mode["kind"]>("off");
  const set = (m: Mode) => { kind.current = m.kind; setMode(m); };

  useEffect(() => {
    const hold = tabHolder(HOLD_MS);
    let timer = 0;
    const clearBadges = () => {
      for (const p of shown.current) badgeOn(p)?.removeAttribute("data-key");
      shown.current = [];
    };
    const leave = () => { clearBadges(); scope.current = null; set({ kind: "off" }); };

    const foldAll = () => {
      clearBadges();
      scope.current = null;
      const list = places();
      for (const p of list) if (p.matches("section.sec")) p.dispatchEvent(new Event(FOLD_EVENT));
      const numbered = badges(list);
      for (const [p, n] of numbered) badgeOn(p)?.setAttribute("data-key", String(n));
      shown.current = numbered.map(([p]) => p);
      // the focus leaves what folded away and waits on the body; the body goes back to its top, where the numbers are
      const main = document.querySelector<HTMLElement>("main.main");
      main?.focus({ preventScroll: true });
      main?.scrollTo({ top: 0 });
      window.scrollTo({ top: 0 });
      set({ kind: "badges", count: numbered.length });
    };

    const pick = (n: number) => {
      const p = shown.current[n - 1];
      if (!p?.isConnected) return;
      clearBadges();
      if (p.matches("section.sec")) p.dispatchEvent(new Event(OPEN_EVENT)); // the others stay folded ("Stay folded")
      scope.current = p;
      const first = controls(p)[0] ?? badgeOn(p);
      first?.focus();
      first?.scrollIntoView({ block: "nearest" });
      set({ kind: "inside", n });
    };

    const down = (e: KeyboardEvent) => {
      if (kind.current === "badges") {
        const n = numberKey(e);
        if (n) { e.preventDefault(); e.stopPropagation(); if (n <= shown.current.length) pick(n); return; }
        if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); leave(); return; }
        if (!isPlainTab(e) && !["Shift", "Control", "Alt", "Meta"].includes(e.key)) leave(); // any other key: the numbers go, the key works
      }
      if (!isPlainTab(e) || inPopup(document.activeElement)) return;
      const r = hold.down(e, performance.now());
      if (r !== "tap") {
        e.preventDefault(); // a held Tab never moves the focus
        if (r === "hold") { clearTimeout(timer); foldAll(); }
        return;
      }
      clearTimeout(timer);
      timer = window.setTimeout(() => { if (hold.tick(performance.now())) foldAll(); }, HOLD_MS);
      const place = scope.current;
      if (!place) return; // outside a picked section a tap is the browser's own Tab
      if (!place.isConnected) { leave(); return; }
      e.preventDefault();
      const list = controls(place);
      const at = loopAt(list.indexOf(document.activeElement as HTMLElement), list.length, e.shiftKey);
      (list[at] ?? badgeOn(place))?.focus();
    };
    const up = (e: KeyboardEvent) => { if (hold.up(e)) clearTimeout(timer); };
    // a click or a popup that takes the focus out of the picked section ends the loop
    const focusIn = (e: FocusEvent) => {
      const place = scope.current;
      if (place && !place.contains(e.target as Node)) { scope.current = null; set({ kind: "off" }); }
    };
    const blur = () => { hold.reset(); clearTimeout(timer); };
    document.addEventListener("keydown", down, true);
    document.addEventListener("keyup", up, true);
    document.addEventListener("focusin", focusIn);
    window.addEventListener("blur", blur);
    return () => {
      clearTimeout(timer);
      document.removeEventListener("keydown", down, true);
      document.removeEventListener("keyup", up, true);
      document.removeEventListener("focusin", focusIn);
      window.removeEventListener("blur", blur);
      clearBadges();
    };
  }, []);

  // the hint sits in the top bar, in its flow as the mockup draws it (a floating hint was drawn over text on a phone)
  const bar = document.querySelector<HTMLElement>("header.top");
  if (mode.kind === "off" || !bar) return null;
  return createPortal(
    <span className="tab-hold-hint muted" role="status" aria-live="polite">
      {mode.kind === "badges"
        ? `Sections folded · press 1 to ${mode.count} · Esc hides the numbers`
        : `In section ${mode.n} · Tab next · Shift + Tab back · hold Tab to leave`}
    </span>,
    bar,
  );
}
