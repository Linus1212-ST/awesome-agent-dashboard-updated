import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { FOLD_EVENT, OPEN_EVENT, arrowPage, badges, isPlainTab, loopAt, numberKey, pageStep, pages, tabHolder, HOLD_MS } from "./keyNav";

// s8 (the owner, 2026-12-14): "I'll need hotkey Tab to transverse through sections with smoother and lesser steps
// action"; "when hold tab I want all section folded, then with this the normal tab will move inside the section"
// (dec:741). Picks (dec:742): after a number "Stay folded"; plain Tab on the last control of the open section goes
// "Back to its first control".
// Hold Tab: every section of the body folds, the top bar is section 1 and the body's sections 2 to 9 in page order,
// each with a number badge. A number opens its section (the others stay folded) and puts the focus on its first
// control; then plain Tab and Shift + Tab go around inside it. Hold Tab again to leave. A quick tap stays a plain Tab.
// Q8 (the owner, 2026-12-15, "If more than 5 then I cannot see what out of the screen, I'm thinking of a popup to show
// the headers with number"; pick "A: popup, one key each", note "do 1 to 9 as one page, transverse through page with
// left + right arrow"): the hold also opens a popup listing the section heads with their keys, 9 to a page; Left and
// Right turn the page, the badges on the heads follow the page shown, and a click on a row picks it too.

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

// the sections right inside a place (in no section between), in page order
const kids = (p: HTMLElement) => [...p.querySelectorAll<HTMLElement>("section.sec")].filter((s) => s.parentElement?.closest("section.sec") === p);

// Q8 follow-up (the owner, 2026-12-15: "list open sub-sections indented under their section"): an entry is a body
// section or, under it, a sub-section that was on screen (its sections open) when Tab was held. The hold folds the
// body, so a sub-section is kept as its way down: the place, then at each level its index among the sections right
// inside the one above.
type Entry = { place: HTMLElement; path: number[]; title: string };
function entries(list: HTMLElement[]): Entry[] {
  const out: Entry[] = [];
  const walk = (place: HTMLElement, at: HTMLElement, path: number[]) =>
    kids(at).forEach((k, i) => {
      if (!(k.checkVisibility?.() ?? true)) return;
      out.push({ place, path: [...path, i], title: titleOf(k) });
      walk(place, k, [...path, i]);
    });
  for (const p of list) {
    out.push({ place: p, path: [], title: titleOf(p) });
    if (p.matches("section.sec")) walk(p, p, []);
  }
  return out;
}
// opens the entry's sections from the place down; the last one opened is the section a plain Tab goes around in
function openTo(e: Entry): HTMLElement {
  let at = e.place;
  if (at.matches("section.sec")) at.dispatchEvent(new Event(OPEN_EVENT));
  for (const i of e.path) {
    const k = kids(at)[i];
    if (!k) break;
    k.dispatchEvent(new Event(OPEN_EVENT));
    at = k;
  }
  return at;
}

// a popup (the search, the item list, a dialog) keeps Tab for itself
const inPopup = (el: Element | null) => !!el?.closest?.("[role=dialog], .key-pop");

type Row = { n: number; title: string; depth: number };
type Mode = { kind: "off" } | { kind: "badges"; count: number; page: number; rows: Row[] } | { kind: "inside"; n: number };

// the name a place shows in the popup: a section's head text, or "Top bar"
// (its text pieces joined by spaces: a step head's chips ran into its name, "Tab splitnew v4")
function titleOf(p: HTMLElement): string {
  if (!p.matches("section.sec")) return "Top bar";
  const head = p.querySelector(":scope > .sec-wrap > .sec-head .sec-title");
  const parts: string[] = [];
  if (head) for (const w = document.createTreeWalker(head, NodeFilter.SHOW_TEXT); w.nextNode(); ) parts.push(w.currentNode.textContent ?? "");
  return parts.join(" ").replace(/\s+/g, " ").trim() || "Section";
}

export function TabHold() {
  const [mode, setMode] = useState<Mode>({ kind: "off" });
  const shown = useRef<Entry[]>([]); // the entries of the page shown, in key order, while the badges show
  const all = useRef<Entry[]>([]); // every numbered entry, while the popup shows
  const page = useRef(0);
  const pickRef = useRef<(n: number) => void>(() => {});
  const leaveRef = useRef<() => void>(() => {});
  const scope = useRef<HTMLElement | null>(null); // the open section a plain Tab goes around in
  const kind = useRef<Mode["kind"]>("off");
  const set = (m: Mode) => { kind.current = m.kind; setMode(m); };

  useEffect(() => {
    const hold = tabHolder(HOLD_MS);
    let timer = 0;
    const clearBadges = () => {
      for (const e of shown.current) if (!e.path.length) badgeOn(e.place)?.removeAttribute("data-key");
      shown.current = [];
    };
    const leave = () => { clearBadges(); scope.current = null; set({ kind: "off" }); };

    const leaveAll = () => { all.current = []; leave(); };
    // the badges and the popup rows of one page (9 places)
    const showPage = (at: number) => {
      clearBadges();
      page.current = at;
      const numbered = badges(all.current, at);
      // a badge goes on a body section's head; a sub-section is folded away, so its key is in the popup only
      for (const [e, n] of numbered) if (!e.path.length) badgeOn(e.place)?.setAttribute("data-key", String(n));
      shown.current = numbered.map(([e]) => e);
      set({ kind: "badges", count: all.current.length, page: at, rows: numbered.map(([e, n]) => ({ n, title: e.title, depth: e.path.length })) });
    };

    const foldAll = () => {
      clearBadges();
      scope.current = null;
      const list = places();
      all.current = entries(list); // read before the fold: the open sub-sections are still on the page
      for (const p of list) if (p.matches("section.sec")) p.dispatchEvent(new Event(FOLD_EVENT));
      // the focus leaves what folded away and waits on the body; the body goes back to its top, where the numbers are
      const main = document.querySelector<HTMLElement>("main.main");
      main?.focus({ preventScroll: true });
      main?.scrollTo({ top: 0 });
      window.scrollTo({ top: 0 });
      showPage(0);
    };

    const pick = (n: number) => {
      const e = shown.current[n - 1];
      if (!e?.place.isConnected) return;
      clearBadges();
      all.current = [];
      const p = openTo(e); // the others stay folded ("Stay folded")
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
        const by = arrowPage(e);
        if (by) { e.preventDefault(); e.stopPropagation(); showPage(pageStep(page.current, all.current.length, by)); return; }
        if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); leaveAll(); return; }
        if (!isPlainTab(e) && !["Shift", "Control", "Alt", "Meta"].includes(e.key)) leaveAll(); // any other key: the numbers go, the key works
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
    pickRef.current = pick;
    leaveRef.current = leaveAll;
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
  const many = mode.kind === "badges" ? pages(mode.count) : 1;
  const hint = createPortal(
    <span className="tab-hold-hint muted" role="status" aria-live="polite">
      {mode.kind === "badges"
        ? `Sections folded · press 1 to ${mode.rows.length}${many > 1 ? " · ← → pages" : ""} · Esc hides the numbers`
        : `In section ${mode.n} · Tab next · Shift + Tab back · hold Tab to leave`}
    </span>,
    bar,
  );
  if (mode.kind !== "badges") return hint;
  // the popup: one page of section heads with their keys; the focus stays on the body, so the keys reach the handler
  return (
    <>
      {hint}
      {createPortal(
        <>
          <div className="key-pop-back tab-hold-back" onMouseDown={(e) => { e.preventDefault(); leaveRef.current(); }} />
          <div className="key-pop tab-hold-pop" aria-label="Sections">
            <div className="tab-hold-pop-head muted">
              Sections · {mode.count}{many > 1 ? ` · page ${mode.page + 1} of ${many} · ← → pages` : ""} · press the key to open one · Esc closes
            </div>
            <ol className="tab-hold-list">
              {mode.rows.map((r) => (
                <li key={r.n} className={r.depth ? "tab-hold-sub" : undefined} style={r.depth ? { paddingLeft: `${r.depth * 2}rem` } : undefined}>
                  <button type="button" tabIndex={-1} className="tab-hold-row" onMouseDown={(e) => e.preventDefault()} onClick={() => pickRef.current(r.n)}>
                    <span className="tab-hold-key">{r.n}</span>
                    <span className="tab-hold-name">{r.title}</span>
                  </button>
                </li>
              ))}
            </ol>
          </div>
        </>,
        document.body,
      )}
    </>
  );
}
